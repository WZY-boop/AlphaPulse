package com.alphapulse.controller;

import com.alphapulse.common.annotation.RateLimit;
import com.alphapulse.common.dto.ApiResponse;
import com.alphapulse.common.security.SecurityUtils;
import com.alphapulse.common.validation.Validators;
import com.alphapulse.domain.strategy.Strategy;
import com.alphapulse.service.StrategyService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.Size;
import lombok.Data;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

import static com.alphapulse.common.logging.LogFields.requestId;
import static com.alphapulse.common.logging.LogFields.resourceId;
import static com.alphapulse.common.logging.LogFields.result;
import static com.alphapulse.common.logging.LogFields.userId;

@Slf4j
@RestController
@RequestMapping("/api/strategies")
@RequiredArgsConstructor
public class StrategyController {

    private final StrategyService strategyService;

    @GetMapping
    @RateLimit(capacity = 30, rate = 30, timeUnit = 60, keyType = RateLimit.KeyType.USER)
    public ApiResponse<List<Strategy>> getStrategies(
        @RequestParam(required = false) @Positive(message = "{validation.user.id.positive}") Long userId
    ) {
        Long currentUserId = SecurityUtils.getCurrentUserIdOrThrow();
        if (userId != null && !userId.equals(currentUserId)) {
            log.warn(
                "event=strategy.api.list requestId={} userId={} resourceId={} result={} reason=cross_user_access",
                requestId(),
                userId(currentUserId),
                resourceId(userId),
                result("denied")
            );
            throw new AccessDeniedException("error.permission.strategy_view_denied");
        }

        List<Strategy> strategies = strategyService.findByUserId(currentUserId);
        log.info(
            "event=strategy.api.list requestId={} userId={} resourceId={} result={} count={}",
            requestId(),
            userId(currentUserId),
            resourceId(currentUserId),
            result("success"),
            strategies.size()
        );
        return ApiResponse.success(strategies);
    }

    @GetMapping("/{id}")
    public ApiResponse<Strategy> getStrategy(
        @PathVariable @Positive(message = "{validation.strategy.id.positive}") Long id
    ) {
        Long currentUserId = SecurityUtils.getCurrentUserIdOrThrow();
        Strategy strategy = strategyService.getStrategyForUser(currentUserId, id);
        log.info(
            "event=strategy.api.get requestId={} userId={} resourceId={} result={}",
            requestId(),
            userId(currentUserId),
            resourceId(id),
            result("success")
        );
        return ApiResponse.success(strategy);
    }

    @PostMapping
    public ApiResponse<Strategy> createStrategy(@Valid @RequestBody CreateStrategyRequest request) {
        Long currentUserId = SecurityUtils.getCurrentUserIdOrThrow();
        if (request.getUserId() != null && !request.getUserId().equals(currentUserId)) {
            log.warn(
                "event=strategy.api.create requestId={} userId={} resourceId={} result={} reason=cross_user_create",
                requestId(),
                userId(currentUserId),
                resourceId(request.getUserId()),
                result("denied")
            );
            throw new AccessDeniedException("error.permission.strategy_create_denied");
        }

        String safeName = Validators.validateSafeText(request.getName(), "策略名称", 100);
        request.setName(safeName);

        Strategy strategy = strategyService.createStrategy(
            currentUserId,
            request.getName(),
            request.getParameters()
        );

        log.info(
            "event=strategy.api.create requestId={} userId={} resourceId={} result={} strategyName={}",
            requestId(),
            userId(currentUserId),
            resourceId(strategy.getId()),
            result("success"),
            strategy.getName()
        );
        return ApiResponse.success(strategy);
    }

    @PutMapping("/{id}")
    public ApiResponse<Strategy> updateStrategy(
        @PathVariable @Positive(message = "{validation.strategy.id.positive}") Long id,
        @Valid @RequestBody UpdateStrategyRequest request
    ) {
        Long currentUserId = SecurityUtils.getCurrentUserIdOrThrow();

        String safeName = request.getName();
        if (safeName != null) {
            safeName = Validators.validateSafeText(safeName, "策略名称", 100);
            request.setName(safeName);
        }

        Strategy strategy = strategyService.updateStrategyForUser(
            currentUserId,
            id,
            request.getName(),
            request.getParameters()
        );

        log.info(
            "event=strategy.api.update requestId={} userId={} resourceId={} result={}",
            requestId(),
            userId(currentUserId),
            resourceId(strategy.getId()),
            result("success")
        );
        return ApiResponse.success(strategy);
    }

    @DeleteMapping("/{id}")
    public ApiResponse<Void> deleteStrategy(
        @PathVariable @Positive(message = "{validation.strategy.id.positive}") Long id
    ) {
        Long currentUserId = SecurityUtils.getCurrentUserIdOrThrow();
        strategyService.deleteStrategyForUser(currentUserId, id);
        log.info(
            "event=strategy.api.delete requestId={} userId={} resourceId={} result={}",
            requestId(),
            userId(currentUserId),
            resourceId(id),
            result("success")
        );
        return ApiResponse.success(null);
    }

    @Data
    static class CreateStrategyRequest {
        @Positive(message = "{validation.user.id.positive}")
        private Long userId;

        @NotBlank(message = "{validation.strategy.name.required}")
        @Size(min = 1, max = 100, message = "{validation.strategy.name.length}")
        private String name;

        private Map<String, Object> parameters;
    }

    @Data
    static class UpdateStrategyRequest {
        @Size(max = 100, message = "{validation.strategy.name.max}")
        private String name;

        private Map<String, Object> parameters;
    }
}

package com.alphapulse.controller;

import com.alphapulse.common.dto.ApiResponse;
import com.alphapulse.common.security.SecurityUtils;
import com.alphapulse.domain.account.Account;
import com.alphapulse.service.AccountService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;
import lombok.Data;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.math.BigDecimal;
import java.util.List;

import static com.alphapulse.common.logging.LogFields.requestId;
import static com.alphapulse.common.logging.LogFields.resourceId;
import static com.alphapulse.common.logging.LogFields.result;
import static com.alphapulse.common.logging.LogFields.userId;

@Slf4j
@RestController
@RequestMapping("/api/accounts")
@RequiredArgsConstructor
public class AccountController {

    private final AccountService accountService;

    @GetMapping("/{id}")
    public ApiResponse<Account> getAccount(
        @PathVariable @Positive(message = "{validation.account.id.positive}") Long id
    ) {
        Long currentUserId = SecurityUtils.getCurrentUserIdOrThrow();
        Account account = accountService.getAccountForUser(currentUserId, id);
        log.info(
            "event=account.api.get requestId={} userId={} resourceId={} result={}",
            requestId(),
            userId(currentUserId),
            resourceId(id),
            result("success")
        );
        return ApiResponse.success(account);
    }

    @GetMapping("/user/{userId}")
    public ApiResponse<List<Account>> getUserAccounts(
        @PathVariable @Positive(message = "{validation.user.id.positive}") Long userId
    ) {
        Long currentUserId = SecurityUtils.getCurrentUserIdOrThrow();
        if (!currentUserId.equals(userId)) {
            log.warn(
                "event=account.api.list requestId={} userId={} resourceId={} result={} reason=cross_user_access",
                requestId(),
                userId(currentUserId),
                resourceId(userId),
                result("denied")
            );
            throw new AccessDeniedException("error.permission.account_view_denied");
        }

        List<Account> accounts = accountService.findByUserId(currentUserId);
        log.info(
            "event=account.api.list requestId={} userId={} resourceId={} result={} count={}",
            requestId(),
            userId(currentUserId),
            resourceId(currentUserId),
            result("success"),
            accounts.size()
        );
        return ApiResponse.success(accounts);
    }

    @PostMapping
    public ApiResponse<Account> createAccount(@Valid @RequestBody CreateAccountRequest request) {
        Long currentUserId = SecurityUtils.getCurrentUserIdOrThrow();
        if (request.getUserId() != null && !request.getUserId().equals(currentUserId)) {
            log.warn(
                "event=account.api.create requestId={} userId={} resourceId={} result={} reason=cross_user_create",
                requestId(),
                userId(currentUserId),
                resourceId(request.getUserId()),
                result("denied")
            );
            throw new AccessDeniedException("error.permission.account_create_denied");
        }

        Account account = accountService.createAccount(
            currentUserId,
            request.getInitialBalance()
        );
        log.info(
            "event=account.api.create requestId={} userId={} resourceId={} result={}",
            requestId(),
            userId(currentUserId),
            resourceId(account.getId()),
            result("success")
        );
        return ApiResponse.success(account);
    }

    @PostMapping("/{id}/deposit")
    public ApiResponse<Account> deposit(
        @PathVariable @Positive(message = "{validation.account.id.positive}") Long id,
        @Valid @RequestBody DepositRequest request
    ) {
        Long currentUserId = SecurityUtils.getCurrentUserIdOrThrow();
        Account account = accountService.depositForUser(currentUserId, id, request.getAmount());
        log.info(
            "event=account.api.deposit requestId={} userId={} resourceId={} result={} amount={}",
            requestId(),
            userId(currentUserId),
            resourceId(id),
            result("success"),
            request.getAmount()
        );
        return ApiResponse.success(account);
    }

    @PostMapping("/{id}/withdraw")
    public ApiResponse<Account> withdraw(
        @PathVariable @Positive(message = "{validation.account.id.positive}") Long id,
        @Valid @RequestBody WithdrawRequest request
    ) {
        Long currentUserId = SecurityUtils.getCurrentUserIdOrThrow();
        Account account = accountService.withdrawForUser(currentUserId, id, request.getAmount());
        log.info(
            "event=account.api.withdraw requestId={} userId={} resourceId={} result={} amount={}",
            requestId(),
            userId(currentUserId),
            resourceId(id),
            result("success"),
            request.getAmount()
        );
        return ApiResponse.success(account);
    }

    @Data
    static class CreateAccountRequest {
        @Positive(message = "{validation.user.id.positive}")
        private Long userId;

        @NotNull(message = "{validation.amount.initial.required}")
        @DecimalMin(value = "0.00", inclusive = true, message = "{validation.amount.initial.non_negative}")
        private BigDecimal initialBalance;
    }

    @Data
    static class DepositRequest {
        @NotNull(message = "{validation.amount.deposit.required}")
        @DecimalMin(value = "0.01", inclusive = true, message = "{validation.amount.deposit.positive}")
        private BigDecimal amount;
    }

    @Data
    static class WithdrawRequest {
        @NotNull(message = "{validation.amount.withdraw.required}")
        @DecimalMin(value = "0.01", inclusive = true, message = "{validation.amount.withdraw.positive}")
        private BigDecimal amount;
    }
}

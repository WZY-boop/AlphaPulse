package com.alphapulse.service;

import com.alphapulse.common.exception.BusinessException;
import com.alphapulse.common.exception.ErrorCode;
import com.alphapulse.domain.strategy.Strategy;
import com.alphapulse.domain.strategy.StrategyRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Map;
import java.util.Optional;

import static com.alphapulse.common.logging.LogFields.requestId;
import static com.alphapulse.common.logging.LogFields.resourceId;
import static com.alphapulse.common.logging.LogFields.result;
import static com.alphapulse.common.logging.LogFields.userId;

@Slf4j
@Service
@RequiredArgsConstructor
public class StrategyService {

    private final StrategyRepository strategyRepository;

    @Transactional
    public Strategy createStrategy(Long userId, String name, Map<String, Object> parameters) {
        validateUserId(userId);
        validateStrategyName(name);

        Strategy strategy = new Strategy();
        strategy.setUserId(userId);
        strategy.setName(name.trim());
        strategy.setParametersJson(parameters);

        Strategy saved = strategyRepository.save(strategy);
        log.info(
            "event=strategy.create requestId={} userId={} resourceId={} result={} strategyName={}",
            requestId(),
            userId(userId),
            resourceId(saved.getId()),
            result("success"),
            saved.getName()
        );
        return saved;
    }

    public Optional<Strategy> findById(Long id) {
        if (id == null) {
            return Optional.empty();
        }
        return strategyRepository.findById(id);
    }

    public Optional<Strategy> findByIdAndUserId(Long id, Long userId) {
        if (id == null || userId == null) {
            return Optional.empty();
        }
        return strategyRepository.findByIdAndUserId(id, userId);
    }

    public List<Strategy> findByUserId(Long userId) {
        validateUserId(userId);
        return strategyRepository.findByUserId(userId);
    }

    public Strategy getStrategyForUser(Long userId, Long strategyId) {
        return getStrategyOwnedByUser(strategyId, userId);
    }

    @Transactional
    public Strategy updateStrategy(Long id, String name, Map<String, Object> parameters) {
        if (id == null) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.strategy.id_required");
        }

        Strategy strategy = strategyRepository.findById(id)
            .orElseThrow(() -> new BusinessException(ErrorCode.STRATEGY_NOT_FOUND));

        updateStrategyFields(strategy, name, parameters);
        Strategy saved = strategyRepository.save(strategy);
        log.info(
            "event=strategy.update requestId={} userId={} resourceId={} result={} strategyName={}",
            requestId(),
            userId(saved.getUserId()),
            resourceId(saved.getId()),
            result("success"),
            saved.getName()
        );
        return saved;
    }

    @Transactional
    public Strategy updateStrategyForUser(Long userId, Long id, String name, Map<String, Object> parameters) {
        validateUserId(userId);
        if (id == null) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.strategy.id_required");
        }

        Strategy strategy = getStrategyOwnedByUser(id, userId);
        updateStrategyFields(strategy, name, parameters);

        Strategy saved = strategyRepository.save(strategy);
        log.info(
            "event=strategy.update requestId={} userId={} resourceId={} result={} strategyName={}",
            requestId(),
            userId(userId),
            resourceId(saved.getId()),
            result("success"),
            saved.getName()
        );
        return saved;
    }

    @Transactional
    public void deleteStrategy(Long id) {
        if (id == null) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.strategy.id_required");
        }

        if (!strategyRepository.existsById(id)) {
            throw new BusinessException(ErrorCode.STRATEGY_NOT_FOUND);
        }

        strategyRepository.deleteById(id);
        log.info(
            "event=strategy.delete requestId={} userId={} resourceId={} result={}",
            requestId(),
            userId(),
            resourceId(id),
            result("success")
        );
    }

    @Transactional
    public void deleteStrategyForUser(Long userId, Long id) {
        validateUserId(userId);
        if (id == null) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.strategy.id_required");
        }

        Strategy strategy = getStrategyOwnedByUser(id, userId);
        strategyRepository.deleteById(strategy.getId());
        log.info(
            "event=strategy.delete requestId={} userId={} resourceId={} result={}",
            requestId(),
            userId(userId),
            resourceId(strategy.getId()),
            result("success")
        );
    }

    private void updateStrategyFields(Strategy strategy, String name, Map<String, Object> parameters) {
        if (name != null) {
            String trimmedName = name.trim();
            if (trimmedName.isEmpty()) {
                throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.strategy.name_required");
            }
            strategy.setName(trimmedName);
        }
        if (parameters != null) {
            strategy.setParametersJson(parameters);
        }
    }

    private void validateUserId(Long userId) {
        if (userId == null) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.user.id_required");
        }
    }

    private void validateStrategyName(String name) {
        if (name == null || name.trim().isEmpty()) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.strategy.name_required");
        }
    }

    private Strategy getStrategyOwnedByUser(Long strategyId, Long userId) {
        Strategy strategy = strategyRepository.findById(strategyId)
            .orElseThrow(() -> new BusinessException(ErrorCode.STRATEGY_NOT_FOUND));

        if (!strategy.getUserId().equals(userId)) {
            log.warn(
                "event=strategy.access requestId={} userId={} resourceId={} result={} ownerUserId={}",
                requestId(),
                userId(userId),
                resourceId(strategyId),
                result("denied"),
                strategy.getUserId()
            );
            throw new AccessDeniedException("error.strategy.access_denied");
        }

        return strategy;
    }
}

package com.alphapulse.service;

import com.alphapulse.common.exception.BusinessException;
import com.alphapulse.common.exception.ErrorCode;
import com.alphapulse.domain.account.Account;
import com.alphapulse.domain.account.AccountRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.util.List;
import java.util.Optional;

import static com.alphapulse.common.logging.LogFields.requestId;
import static com.alphapulse.common.logging.LogFields.resourceId;
import static com.alphapulse.common.logging.LogFields.result;
import static com.alphapulse.common.logging.LogFields.userId;

@Slf4j
@Service
@RequiredArgsConstructor
public class AccountService {

    private final AccountRepository accountRepository;

    @Transactional
    public Account createAccount(Long userId, BigDecimal initialBalance) {
        validateUserId(userId);

        if (initialBalance == null) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.account.initial_balance_required");
        }
        if (initialBalance.compareTo(BigDecimal.ZERO) < 0) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.account.initial_balance_negative");
        }

        Account account = new Account();
        account.setUserId(userId);
        account.setBalance(initialBalance);
        account.setInitialBalance(initialBalance);

        Account saved = accountRepository.save(account);
        log.info(
            "event=account.create requestId={} userId={} resourceId={} result={} initialBalance={}",
            requestId(),
            userId(userId),
            resourceId(saved.getId()),
            result("success"),
            saved.getInitialBalance()
        );
        return saved;
    }

    public Optional<Account> findById(Long id) {
        if (id == null) {
            return Optional.empty();
        }
        return accountRepository.findById(id);
    }

    public Optional<Account> findByIdAndUserId(Long id, Long userId) {
        if (id == null || userId == null) {
            return Optional.empty();
        }
        return accountRepository.findByIdAndUserId(id, userId);
    }

    public List<Account> findByUserId(Long userId) {
        validateUserId(userId);
        return accountRepository.findByUserId(userId);
    }

    public Account getAccountForUser(Long userId, Long accountId) {
        return getAccountOwnedByUser(accountId, userId);
    }

    @Transactional
    public Account deposit(Long id, BigDecimal amount) {
        validateAmountAndId(id, amount, "error.account.deposit_amount_required", "error.account.deposit_amount_positive");

        Account account = accountRepository.findById(id)
            .orElseThrow(() -> new BusinessException(ErrorCode.DATA_NOT_FOUND, "error.account.not_found"));

        account.setBalance(account.getBalance().add(amount));
        Account saved = accountRepository.save(account);
        log.info(
            "event=account.deposit requestId={} userId={} resourceId={} result={} amount={} newBalance={}",
            requestId(),
            userId(),
            resourceId(id),
            result("success"),
            amount,
            saved.getBalance()
        );
        return saved;
    }

    @Transactional
    public Account depositForUser(Long userId, Long id, BigDecimal amount) {
        validateAmountAndId(id, amount, "error.account.deposit_amount_required", "error.account.deposit_amount_positive");
        Account account = getAccountOwnedByUser(id, userId);

        account.setBalance(account.getBalance().add(amount));
        Account saved = accountRepository.save(account);
        log.info(
            "event=account.deposit requestId={} userId={} resourceId={} result={} amount={} newBalance={}",
            requestId(),
            userId(userId),
            resourceId(id),
            result("success"),
            amount,
            saved.getBalance()
        );
        return saved;
    }

    @Transactional
    public Account withdraw(Long id, BigDecimal amount) {
        validateAmountAndId(id, amount, "error.account.withdraw_amount_required", "error.account.withdraw_amount_positive");

        Account account = accountRepository.findById(id)
            .orElseThrow(() -> new BusinessException(ErrorCode.DATA_NOT_FOUND, "error.account.not_found"));

        if (account.getBalance().compareTo(amount) < 0) {
            log.warn(
                "event=account.withdraw requestId={} userId={} resourceId={} result={} reason=insufficient_balance balance={} requestedAmount={}",
                requestId(),
                userId(),
                resourceId(id),
                result("failed"),
                account.getBalance(),
                amount
            );
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.account.balance_insufficient");
        }

        account.setBalance(account.getBalance().subtract(amount));
        Account saved = accountRepository.save(account);
        log.info(
            "event=account.withdraw requestId={} userId={} resourceId={} result={} amount={} newBalance={}",
            requestId(),
            userId(),
            resourceId(id),
            result("success"),
            amount,
            saved.getBalance()
        );
        return saved;
    }

    @Transactional
    public Account withdrawForUser(Long userId, Long id, BigDecimal amount) {
        validateAmountAndId(id, amount, "error.account.withdraw_amount_required", "error.account.withdraw_amount_positive");
        Account account = getAccountOwnedByUser(id, userId);

        if (account.getBalance().compareTo(amount) < 0) {
            log.warn(
                "event=account.withdraw requestId={} userId={} resourceId={} result={} reason=insufficient_balance balance={} requestedAmount={}",
                requestId(),
                userId(userId),
                resourceId(id),
                result("failed"),
                account.getBalance(),
                amount
            );
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.account.balance_insufficient");
        }

        account.setBalance(account.getBalance().subtract(amount));
        Account saved = accountRepository.save(account);
        log.info(
            "event=account.withdraw requestId={} userId={} resourceId={} result={} amount={} newBalance={}",
            requestId(),
            userId(userId),
            resourceId(id),
            result("success"),
            amount,
            saved.getBalance()
        );
        return saved;
    }

    private void validateUserId(Long userId) {
        if (userId == null) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.user.id_required");
        }
    }

    private void validateAmountAndId(Long id, BigDecimal amount, String amountRequiredKey, String amountPositiveKey) {
        if (id == null) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.account.id_required");
        }
        if (amount == null) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, amountRequiredKey);
        }
        if (amount.compareTo(BigDecimal.ZERO) <= 0) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, amountPositiveKey);
        }
    }

    private Account getAccountOwnedByUser(Long accountId, Long userId) {
        if (userId == null) {
            throw new BusinessException(ErrorCode.UNAUTHORIZED);
        }

        Account account = accountRepository.findById(accountId)
            .orElseThrow(() -> new BusinessException(ErrorCode.DATA_NOT_FOUND, "error.account.not_found"));

        if (!account.getUserId().equals(userId)) {
            log.warn(
                "event=account.access requestId={} userId={} resourceId={} result={} ownerUserId={}",
                requestId(),
                userId(userId),
                resourceId(accountId),
                result("denied"),
                account.getUserId()
            );
            throw new AccessDeniedException("error.account.access_denied");
        }

        return account;
    }
}

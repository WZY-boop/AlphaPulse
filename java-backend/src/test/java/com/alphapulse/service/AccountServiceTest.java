package com.alphapulse.service;

import com.alphapulse.domain.account.Account;
import com.alphapulse.domain.account.AccountRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.math.BigDecimal;
import java.util.Arrays;
import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class AccountServiceTest {

    @Mock
    private AccountRepository accountRepository;

    @InjectMocks
    private AccountService accountService;

    private Account testAccount;

    @BeforeEach
    void setUp() {
        testAccount = new Account();
        testAccount.setId(1L);
        testAccount.setUserId(1L);
        testAccount.setBalance(new BigDecimal("10000.00"));
        testAccount.setInitialBalance(new BigDecimal("10000.00"));
    }

    @Test
    void testCreateAccount() {
        // Given
        Long userId = 1L;
        BigDecimal initialBalance = new BigDecimal("10000.00");
        when(accountRepository.save(any(Account.class))).thenReturn(testAccount);

        // When
        Account result = accountService.createAccount(userId, initialBalance);

        // Then
        assertNotNull(result);
        assertEquals(userId, result.getUserId());
        assertEquals(initialBalance, result.getBalance());
        assertEquals(initialBalance, result.getInitialBalance());
        verify(accountRepository, times(1)).save(any(Account.class));
    }

    @Test
    void testFindById() {
        // Given
        Long id = 1L;
        when(accountRepository.findById(id)).thenReturn(Optional.of(testAccount));

        // When
        Optional<Account> result = accountService.findById(id);

        // Then
        assertTrue(result.isPresent());
        assertEquals(testAccount.getId(), result.get().getId());
        verify(accountRepository, times(1)).findById(id);
    }

    @Test
    void testFindByIdNotFound() {
        // Given
        Long id = 999L;
        when(accountRepository.findById(id)).thenReturn(Optional.empty());

        // When
        Optional<Account> result = accountService.findById(id);

        // Then
        assertTrue(result.isEmpty());
        verify(accountRepository, times(1)).findById(id);
    }

    @Test
    void testFindByUserId() {
        // Given
        Long userId = 1L;
        List<Account> accounts = Arrays.asList(testAccount);
        when(accountRepository.findByUserId(userId)).thenReturn(accounts);

        // When
        List<Account> result = accountService.findByUserId(userId);

        // Then
        assertNotNull(result);
        assertEquals(1, result.size());
        assertEquals(testAccount.getId(), result.get(0).getId());
        verify(accountRepository, times(1)).findByUserId(userId);
    }

    @Test
    void testDeposit() {
        // Given
        Long id = 1L;
        BigDecimal amount = new BigDecimal("1000.00");
        when(accountRepository.findById(id)).thenReturn(Optional.of(testAccount));
        when(accountRepository.save(any(Account.class))).thenAnswer(invocation -> {
            Account account = invocation.getArgument(0);
            return account;
        });

        // When
        Account result = accountService.deposit(id, amount);

        // Then
        assertNotNull(result);
        assertEquals(new BigDecimal("11000.00"), result.getBalance());
        verify(accountRepository, times(1)).findById(id);
        verify(accountRepository, times(1)).save(any(Account.class));
    }

    @Test
    void testDepositAccountNotFound() {
        // Given
        Long id = 999L;
        BigDecimal amount = new BigDecimal("1000.00");
        when(accountRepository.findById(id)).thenReturn(Optional.empty());

        // When & Then
        assertThrows(RuntimeException.class, () -> accountService.deposit(id, amount));
        verify(accountRepository, times(1)).findById(id);
        verify(accountRepository, never()).save(any(Account.class));
    }

    @Test
    void testWithdraw() {
        // Given
        Long id = 1L;
        BigDecimal amount = new BigDecimal("1000.00");
        when(accountRepository.findById(id)).thenReturn(Optional.of(testAccount));
        when(accountRepository.save(any(Account.class))).thenAnswer(invocation -> {
            Account account = invocation.getArgument(0);
            return account;
        });

        // When
        Account result = accountService.withdraw(id, amount);

        // Then
        assertNotNull(result);
        assertEquals(new BigDecimal("9000.00"), result.getBalance());
        verify(accountRepository, times(1)).findById(id);
        verify(accountRepository, times(1)).save(any(Account.class));
    }

    @Test
    void testWithdrawInsufficientBalance() {
        // Given
        Long id = 1L;
        BigDecimal amount = new BigDecimal("20000.00");
        when(accountRepository.findById(id)).thenReturn(Optional.of(testAccount));

        // When & Then
        assertThrows(RuntimeException.class, () -> accountService.withdraw(id, amount));
        verify(accountRepository, times(1)).findById(id);
        verify(accountRepository, never()).save(any(Account.class));
    }

    @Test
    void testWithdrawAccountNotFound() {
        // Given
        Long id = 999L;
        BigDecimal amount = new BigDecimal("1000.00");
        when(accountRepository.findById(id)).thenReturn(Optional.empty());

        // When & Then
        assertThrows(RuntimeException.class, () -> accountService.withdraw(id, amount));
        verify(accountRepository, times(1)).findById(id);
        verify(accountRepository, never()).save(any(Account.class));
    }
}

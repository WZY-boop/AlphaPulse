package com.alphapulse.controller;

import com.alphapulse.common.exception.BusinessException;
import com.alphapulse.common.exception.ErrorCode;
import com.alphapulse.common.security.JwtAuthenticationFilter;
import com.alphapulse.domain.account.Account;
import com.alphapulse.service.AccountService;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContext;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.test.web.servlet.MockMvc;

import java.math.BigDecimal;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(AccountController.class)
@AutoConfigureMockMvc(addFilters = false)
class AccountControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @MockBean
    private AccountService accountService;

    @MockBean
    private JwtAuthenticationFilter jwtAuthenticationFilter;

    @Autowired
    private ObjectMapper objectMapper;

    @BeforeEach
    void setUp() {
        authenticateAs(1L, "testuser");
    }

    @AfterEach
    void tearDown() {
        SecurityContextHolder.clearContext();
    }

    @Test
    void testGetAccount() throws Exception {
        Account account = new Account();
        account.setId(1L);
        account.setUserId(1L);
        account.setBalance(new BigDecimal("10000.00"));
        account.setInitialBalance(new BigDecimal("10000.00"));

        when(accountService.getAccountForUser(1L, 1L)).thenReturn(account);

        mockMvc.perform(get("/api/accounts/1"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(200))
                .andExpect(jsonPath("$.data.id").value(1L));
    }

    @Test
    void testGetAccountNotFound() throws Exception {
        when(accountService.getAccountForUser(1L, 999L))
            .thenThrow(new BusinessException(ErrorCode.DATA_NOT_FOUND));

        mockMvc.perform(get("/api/accounts/999"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(ErrorCode.DATA_NOT_FOUND.getCode()));
    }

    @Test
    void testGetUserAccounts() throws Exception {
        Account account = new Account();
        account.setId(1L);
        account.setUserId(1L);
        account.setBalance(new BigDecimal("10000.00"));
        List<Account> accounts = Arrays.asList(account);

        when(accountService.findByUserId(1L)).thenReturn(accounts);

        mockMvc.perform(get("/api/accounts/user/1"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(200))
                .andExpect(jsonPath("$.data").isArray())
                .andExpect(jsonPath("$.data[0].id").value(1L));
    }

    @Test
    void testGetUserAccountsForbidden() throws Exception {
        mockMvc.perform(get("/api/accounts/user/2"))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.code").value(ErrorCode.UNAUTHORIZED.getCode()));
    }

    @Test
    void testCreateAccount() throws Exception {
        Account account = new Account();
        account.setId(1L);
        account.setUserId(1L);
        account.setBalance(new BigDecimal("10000.00"));
        account.setInitialBalance(new BigDecimal("10000.00"));

        when(accountService.createAccount(eq(1L), any(BigDecimal.class))).thenReturn(account);

        AccountController.CreateAccountRequest request = new AccountController.CreateAccountRequest();
        request.setInitialBalance(new BigDecimal("10000.00"));

        mockMvc.perform(post("/api/accounts")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(200))
                .andExpect(jsonPath("$.data.id").value(1L));
    }

    @Test
    void testDeposit() throws Exception {
        Account account = new Account();
        account.setId(1L);
        account.setBalance(new BigDecimal("11000.00"));

        when(accountService.depositForUser(eq(1L), eq(1L), any(BigDecimal.class))).thenReturn(account);

        AccountController.DepositRequest request = new AccountController.DepositRequest();
        request.setAmount(new BigDecimal("1000.00"));

        mockMvc.perform(post("/api/accounts/1/deposit")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(200));
    }

    @Test
    void testWithdraw() throws Exception {
        Account account = new Account();
        account.setId(1L);
        account.setBalance(new BigDecimal("9000.00"));

        when(accountService.withdrawForUser(eq(1L), eq(1L), any(BigDecimal.class))).thenReturn(account);

        AccountController.WithdrawRequest request = new AccountController.WithdrawRequest();
        request.setAmount(new BigDecimal("1000.00"));

        mockMvc.perform(post("/api/accounts/1/withdraw")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(200));
    }

    @Test
    void testCreateAccountInvalidRequest() throws Exception {
        AccountController.CreateAccountRequest request = new AccountController.CreateAccountRequest();

        mockMvc.perform(post("/api/accounts")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isBadRequest());
    }

    private void authenticateAs(Long userId, String username) {
        UsernamePasswordAuthenticationToken authentication = new UsernamePasswordAuthenticationToken(
            username,
            null,
            Collections.singletonList(new SimpleGrantedAuthority("ROLE_USER"))
        );
        authentication.setDetails(new JwtAuthenticationFilter.UserDetailsImpl(userId, username));

        SecurityContext context = SecurityContextHolder.createEmptyContext();
        context.setAuthentication(authentication);
        SecurityContextHolder.setContext(context);
    }
}

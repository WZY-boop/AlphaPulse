package com.alphapulse.controller;

import com.alphapulse.common.exception.ErrorCode;
import com.alphapulse.common.security.JwtAuthenticationFilter;
import com.alphapulse.service.StrategyService;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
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

import java.util.Collections;
import java.util.HashMap;
import java.util.Map;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(StrategyController.class)
@AutoConfigureMockMvc(addFilters = false)
class StrategyControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @MockBean
    private StrategyService strategyService;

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
    @DisplayName("create strategy rejects XSS name")
    void createStrategy_shouldRejectXssName() throws Exception {
        StrategyController.CreateStrategyRequest request = new StrategyController.CreateStrategyRequest();
        request.setUserId(1L);
        request.setName("<script>alert('xss')</script>");

        Map<String, Object> parameters = new HashMap<>();
        parameters.put("fast", 5);
        parameters.put("slow", 20);
        request.setParameters(parameters);

        mockMvc.perform(post("/api/strategies")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.code").value(ErrorCode.INVALID_PARAMETER.getCode()));
    }

    @Test
    @DisplayName("update strategy rejects XSS name")
    void updateStrategy_shouldRejectXssName() throws Exception {
        StrategyController.UpdateStrategyRequest request = new StrategyController.UpdateStrategyRequest();
        request.setName("<img src=x onerror=alert('xss')>");

        mockMvc.perform(put("/api/strategies/{id}", 1L)
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.code").value(ErrorCode.INVALID_PARAMETER.getCode()));
    }

    @Test
    @DisplayName("create strategy forbids mismatched userId")
    void createStrategy_shouldRejectMismatchedUserId() throws Exception {
        StrategyController.CreateStrategyRequest request = new StrategyController.CreateStrategyRequest();
        request.setUserId(2L);
        request.setName("valid-name");
        request.setParameters(Map.of("fast", 5, "slow", 20));

        mockMvc.perform(post("/api/strategies")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
            .andExpect(status().isForbidden())
            .andExpect(jsonPath("$.code").value(ErrorCode.UNAUTHORIZED.getCode()));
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

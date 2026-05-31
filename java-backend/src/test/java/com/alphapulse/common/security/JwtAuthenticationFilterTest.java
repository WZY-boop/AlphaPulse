package com.alphapulse.common.security;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.core.Authentication;

import java.io.IOException;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
@DisplayName("JWT Authentication Filter 测试")
public class JwtAuthenticationFilterTest {

    @Mock
    private JwtTokenProvider tokenProvider;

    @Mock
    private HttpServletRequest request;

    @Mock
    private HttpServletResponse response;

    @Mock
    private FilterChain filterChain;

    @InjectMocks
    private JwtAuthenticationFilter jwtAuthenticationFilter;

    private static final String VALID_TOKEN = "valid.jwt.token";
    private static final String BEARER_TOKEN = "Bearer " + VALID_TOKEN;
    private static final String TEST_USERNAME = "testuser";
    private static final Long TEST_USER_ID = 1L;

    @BeforeEach
    void setUp() {
        SecurityContextHolder.clearContext();
    }

    @Test
    @DisplayName("应该从请求头中提取有效的 JWT Token")
    void shouldExtractValidJwtTokenFromHeader() throws ServletException, IOException {
        // Given
        when(request.getHeader("Authorization")).thenReturn(BEARER_TOKEN);
        when(tokenProvider.validateToken(VALID_TOKEN)).thenReturn(true);
        when(tokenProvider.getUsernameFromToken(VALID_TOKEN)).thenReturn(TEST_USERNAME);
        when(tokenProvider.getUserIdFromToken(VALID_TOKEN)).thenReturn(TEST_USER_ID);

        // When
        jwtAuthenticationFilter.doFilterInternal(request, response, filterChain);

        // Then
        verify(tokenProvider).validateToken(VALID_TOKEN);
        verify(tokenProvider).getUsernameFromToken(VALID_TOKEN);
        verify(tokenProvider).getUserIdFromToken(VALID_TOKEN);
        verify(filterChain).doFilter(request, response);
        
        // 验证认证信息已设置
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        assertNotNull(authentication);
        assertEquals(TEST_USERNAME, authentication.getName());
    }

    @Test
    @DisplayName("应该忽略没有 Authorization 头的请求")
    void shouldIgnoreRequestWithoutAuthorizationHeader() throws ServletException, IOException {
        // Given
        when(request.getHeader("Authorization")).thenReturn(null);

        // When
        jwtAuthenticationFilter.doFilterInternal(request, response, filterChain);

        // Then
        verify(tokenProvider, never()).validateToken(any());
        verify(filterChain).doFilter(request, response);
        
        // 验证认证信息未设置
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        assertNull(authentication);
    }

    @Test
    @DisplayName("应该忽略没有 Bearer 前缀的 Token")
    void shouldIgnoreTokenWithoutBearerPrefix() throws ServletException, IOException {
        // Given
        when(request.getHeader("Authorization")).thenReturn(VALID_TOKEN); // 没有 "Bearer " 前缀

        // When
        jwtAuthenticationFilter.doFilterInternal(request, response, filterChain);

        // Then
        verify(tokenProvider, never()).validateToken(any());
        verify(filterChain).doFilter(request, response);
    }

    @Test
    @DisplayName("应该拒绝无效的 Token")
    void shouldRejectInvalidToken() throws ServletException, IOException {
        // Given
        when(request.getHeader("Authorization")).thenReturn(BEARER_TOKEN);
        when(tokenProvider.validateToken(VALID_TOKEN)).thenReturn(false);

        // When
        jwtAuthenticationFilter.doFilterInternal(request, response, filterChain);

        // Then
        verify(tokenProvider).validateToken(VALID_TOKEN);
        verify(tokenProvider, never()).getUsernameFromToken(any());
        verify(filterChain).doFilter(request, response);
        
        // 验证认证信息未设置
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        assertNull(authentication);
    }

    @Test
    @DisplayName("应该处理 Token 验证异常")
    void shouldHandleTokenValidationException() throws ServletException, IOException {
        // Given
        when(request.getHeader("Authorization")).thenReturn(BEARER_TOKEN);
        when(tokenProvider.validateToken(VALID_TOKEN)).thenThrow(new RuntimeException("Token validation failed"));

        // When
        jwtAuthenticationFilter.doFilterInternal(request, response, filterChain);

        // Then
        verify(filterChain).doFilter(request, response);
        // 验证即使出现异常，过滤器链也会继续执行
    }

    @Test
    @DisplayName("应该正确设置用户详情到认证对象")
    void shouldSetUserDetailsInAuthentication() throws ServletException, IOException {
        // Given
        when(request.getHeader("Authorization")).thenReturn(BEARER_TOKEN);
        when(tokenProvider.validateToken(VALID_TOKEN)).thenReturn(true);
        when(tokenProvider.getUsernameFromToken(VALID_TOKEN)).thenReturn(TEST_USERNAME);
        when(tokenProvider.getUserIdFromToken(VALID_TOKEN)).thenReturn(TEST_USER_ID);

        // When
        jwtAuthenticationFilter.doFilterInternal(request, response, filterChain);

        // Then
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        assertNotNull(authentication);
        assertNotNull(authentication.getDetails());
        
        if (authentication.getDetails() instanceof JwtAuthenticationFilter.UserDetailsImpl) {
            JwtAuthenticationFilter.UserDetailsImpl userDetails = 
                (JwtAuthenticationFilter.UserDetailsImpl) authentication.getDetails();
            assertEquals(TEST_USER_ID, userDetails.getUserId());
            assertEquals(TEST_USERNAME, userDetails.getUsername());
        }
    }

    @Test
    @DisplayName("应该正确设置用户角色")
    void shouldSetUserRole() throws ServletException, IOException {
        // Given
        when(request.getHeader("Authorization")).thenReturn(BEARER_TOKEN);
        when(tokenProvider.validateToken(VALID_TOKEN)).thenReturn(true);
        when(tokenProvider.getUsernameFromToken(VALID_TOKEN)).thenReturn(TEST_USERNAME);
        when(tokenProvider.getUserIdFromToken(VALID_TOKEN)).thenReturn(TEST_USER_ID);

        // When
        jwtAuthenticationFilter.doFilterInternal(request, response, filterChain);

        // Then
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        assertNotNull(authentication);
        assertTrue(authentication.getAuthorities().stream()
                .anyMatch(a -> a.getAuthority().equals("ROLE_USER")));
    }

    @Test
    @DisplayName("应该处理空 Token 字符串")
    void shouldHandleEmptyTokenString() throws ServletException, IOException {
        // Given
        when(request.getHeader("Authorization")).thenReturn("Bearer ");

        // When
        jwtAuthenticationFilter.doFilterInternal(request, response, filterChain);

        // Then
        verify(tokenProvider, never()).validateToken(any());
        verify(filterChain).doFilter(request, response);
    }

    @Test
    @DisplayName("应该处理 Token 解析异常")
    void shouldHandleTokenParsingException() throws ServletException, IOException {
        // Given
        when(request.getHeader("Authorization")).thenReturn(BEARER_TOKEN);
        when(tokenProvider.validateToken(VALID_TOKEN)).thenReturn(true);
        when(tokenProvider.getUsernameFromToken(VALID_TOKEN)).thenThrow(new RuntimeException("Token parsing failed"));

        // When
        jwtAuthenticationFilter.doFilterInternal(request, response, filterChain);

        // Then
        verify(filterChain).doFilter(request, response);
        // 验证即使出现异常，过滤器链也会继续执行
    }

    @Test
    @DisplayName("应该处理用户ID为 null 的情况")
    void shouldHandleNullUserId() throws ServletException, IOException {
        // Given
        when(request.getHeader("Authorization")).thenReturn(BEARER_TOKEN);
        when(tokenProvider.validateToken(VALID_TOKEN)).thenReturn(true);
        when(tokenProvider.getUsernameFromToken(VALID_TOKEN)).thenReturn(TEST_USERNAME);
        when(tokenProvider.getUserIdFromToken(VALID_TOKEN)).thenReturn(null);

        // When
        jwtAuthenticationFilter.doFilterInternal(request, response, filterChain);

        // Then
        verify(filterChain).doFilter(request, response);
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        assertNotNull(authentication);
        
        if (authentication.getDetails() instanceof JwtAuthenticationFilter.UserDetailsImpl) {
            JwtAuthenticationFilter.UserDetailsImpl userDetails = 
                (JwtAuthenticationFilter.UserDetailsImpl) authentication.getDetails();
            assertNull(userDetails.getUserId());
        }
    }

    @Test
    @DisplayName("应该正确处理多个连续请求")
    void shouldHandleMultipleConsecutiveRequests() throws ServletException, IOException {
        // Given
        when(request.getHeader("Authorization")).thenReturn(BEARER_TOKEN);
        when(tokenProvider.validateToken(VALID_TOKEN)).thenReturn(true);
        when(tokenProvider.getUsernameFromToken(VALID_TOKEN)).thenReturn(TEST_USERNAME);
        when(tokenProvider.getUserIdFromToken(VALID_TOKEN)).thenReturn(TEST_USER_ID);

        // When - 执行两次过滤
        jwtAuthenticationFilter.doFilterInternal(request, response, filterChain);
        SecurityContextHolder.clearContext(); // 模拟新请求
        jwtAuthenticationFilter.doFilterInternal(request, response, filterChain);

        // Then
        verify(tokenProvider, times(2)).validateToken(VALID_TOKEN);
        verify(filterChain, times(2)).doFilter(request, response);
    }
}

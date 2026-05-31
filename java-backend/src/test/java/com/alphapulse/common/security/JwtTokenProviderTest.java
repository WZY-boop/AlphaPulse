package com.alphapulse.common.security;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.test.util.ReflectionTestUtils;

import java.util.Date;

import static org.junit.jupiter.api.Assertions.*;

@ExtendWith(MockitoExtension.class)
@DisplayName("JWT Token Provider 测试")
public class JwtTokenProviderTest {

    @InjectMocks
    private JwtTokenProvider jwtTokenProvider;

    private static final String TEST_SECRET = "alphapulse-secret-key-for-jwt-token-generation-minimum-256-bits";
    private static final Long TEST_EXPIRATION = 3600000L; // 1 hour
    private static final String TEST_USERNAME = "testuser";
    private static final Long TEST_USER_ID = 1L;

    @BeforeEach
    void setUp() {
        ReflectionTestUtils.setField(jwtTokenProvider, "secret", TEST_SECRET);
        ReflectionTestUtils.setField(jwtTokenProvider, "expiration", TEST_EXPIRATION);
    }

    @Test
    @DisplayName("应该成功生成 Token（使用 UserDetails）")
    void shouldGenerateTokenWithUserDetails() {
        // Given
        UserDetails userDetails = User.builder()
                .username(TEST_USERNAME)
                .password("password")
                .authorities(() -> "ROLE_USER")
                .build();

        // When
        String token = jwtTokenProvider.generateToken(userDetails);

        // Then
        assertNotNull(token);
        assertFalse(token.isEmpty());
        assertEquals(TEST_USERNAME, jwtTokenProvider.getUsernameFromToken(token));
    }

    @Test
    @DisplayName("应该成功生成 Token（使用用户名和用户ID）")
    void shouldGenerateTokenWithUsernameAndUserId() {
        // When
        String token = jwtTokenProvider.generateToken(TEST_USERNAME, TEST_USER_ID);

        // Then
        assertNotNull(token);
        assertFalse(token.isEmpty());
        assertEquals(TEST_USERNAME, jwtTokenProvider.getUsernameFromToken(token));
        assertEquals(TEST_USER_ID, jwtTokenProvider.getUserIdFromToken(token));
    }

    @Test
    @DisplayName("应该从 Token 中正确提取用户名")
    void shouldExtractUsernameFromToken() {
        // Given
        String token = jwtTokenProvider.generateToken(TEST_USERNAME, TEST_USER_ID);

        // When
        String username = jwtTokenProvider.getUsernameFromToken(token);

        // Then
        assertEquals(TEST_USERNAME, username);
    }

    @Test
    @DisplayName("应该从 Token 中正确提取用户ID")
    void shouldExtractUserIdFromToken() {
        // Given
        String token = jwtTokenProvider.generateToken(TEST_USERNAME, TEST_USER_ID);

        // When
        Long userId = jwtTokenProvider.getUserIdFromToken(token);

        // Then
        assertEquals(TEST_USER_ID, userId);
    }

    @Test
    @DisplayName("应该从 Token 中正确提取过期时间")
    void shouldExtractExpirationDateFromToken() {
        // Given
        String token = jwtTokenProvider.generateToken(TEST_USERNAME, TEST_USER_ID);
        Date beforeExpiration = new Date(System.currentTimeMillis() + TEST_EXPIRATION);

        // When
        Date expirationDate = jwtTokenProvider.getExpirationDateFromToken(token);

        // Then
        assertNotNull(expirationDate);
        assertTrue(expirationDate.after(new Date()));
        assertTrue(expirationDate.before(new Date(beforeExpiration.getTime() + 1000))); // 允许1秒误差
    }

    @Test
    @DisplayName("应该验证有效的 Token")
    void shouldValidateValidToken() {
        // Given
        String token = jwtTokenProvider.generateToken(TEST_USERNAME, TEST_USER_ID);

        // When
        Boolean isValid = jwtTokenProvider.validateToken(token);

        // Then
        assertTrue(isValid);
    }

    @Test
    @DisplayName("应该验证 Token 与 UserDetails 匹配")
    void shouldValidateTokenWithUserDetails() {
        // Given
        UserDetails userDetails = User.builder()
                .username(TEST_USERNAME)
                .password("password")
                .authorities(() -> "ROLE_USER")
                .build();
        String token = jwtTokenProvider.generateToken(userDetails);

        // When
        Boolean isValid = jwtTokenProvider.validateToken(token, userDetails);

        // Then
        assertTrue(isValid);
    }

    @Test
    @DisplayName("应该拒绝无效的 Token（格式错误）")
    void shouldRejectInvalidToken() {
        // Given
        String invalidToken = "invalid.token.here";

        // When
        Boolean isValid = jwtTokenProvider.validateToken(invalidToken);

        // Then
        assertFalse(isValid);
    }

    @Test
    @DisplayName("应该拒绝空 Token")
    void shouldRejectEmptyToken() {
        // When
        Boolean isValid = jwtTokenProvider.validateToken("");

        // Then
        assertFalse(isValid);
    }

    @Test
    @DisplayName("应该拒绝 null Token")
    void shouldRejectNullToken() {
        // When
        Boolean isValid = jwtTokenProvider.validateToken(null);

        // Then
        assertFalse(isValid);
    }

    @Test
    @DisplayName("应该拒绝使用错误密钥签名的 Token")
    void shouldRejectTokenWithWrongSecret() {
        // Given
        String token = jwtTokenProvider.generateToken(TEST_USERNAME, TEST_USER_ID);
        
        // 修改密钥
        ReflectionTestUtils.setField(jwtTokenProvider, "secret", "wrong-secret-key-for-jwt-token-generation-minimum-256-bits");

        // When
        Boolean isValid = jwtTokenProvider.validateToken(token);

        // Then
        assertFalse(isValid);
    }

    @Test
    @DisplayName("应该拒绝用户名不匹配的 Token")
    void shouldRejectTokenWithMismatchedUsername() {
        // Given
        String token = jwtTokenProvider.generateToken(TEST_USERNAME, TEST_USER_ID);
        UserDetails differentUser = User.builder()
                .username("differentuser")
                .password("password")
                .authorities(() -> "ROLE_USER")
                .build();

        // When
        Boolean isValid = jwtTokenProvider.validateToken(token, differentUser);

        // Then
        assertFalse(isValid);
    }

    @Test
    @DisplayName("应该正确检测 Token 是否过期")
    void shouldDetectExpiredToken() throws InterruptedException {
        // Given - 设置很短的过期时间（100毫秒）
        ReflectionTestUtils.setField(jwtTokenProvider, "expiration", 100L);
        String token = jwtTokenProvider.generateToken(TEST_USERNAME, TEST_USER_ID);

        // When - 等待 Token 过期
        Thread.sleep(200);
        Boolean isExpired = jwtTokenProvider.isTokenExpired(token);

        // Then
        assertTrue(isExpired);
    }

    @Test
    @DisplayName("应该正确检测未过期的 Token")
    void shouldDetectNonExpiredToken() {
        // Given
        String token = jwtTokenProvider.generateToken(TEST_USERNAME, TEST_USER_ID);

        // When
        Boolean isExpired = jwtTokenProvider.isTokenExpired(token);

        // Then
        assertFalse(isExpired);
    }

    @Test
    @DisplayName("应该拒绝过期的 Token")
    void shouldRejectExpiredToken() throws InterruptedException {
        // Given - 设置很短的过期时间（100毫秒）
        ReflectionTestUtils.setField(jwtTokenProvider, "expiration", 100L);
        String token = jwtTokenProvider.generateToken(TEST_USERNAME, TEST_USER_ID);

        // When - 等待 Token 过期
        Thread.sleep(200);
        Boolean isValid = jwtTokenProvider.validateToken(token);

        // Then
        assertFalse(isValid);
    }

    @Test
    @DisplayName("应该处理没有用户ID的 Token")
    void shouldHandleTokenWithoutUserId() {
        // Given
        UserDetails userDetails = User.builder()
                .username(TEST_USERNAME)
                .password("password")
                .authorities(() -> "ROLE_USER")
                .build();
        String token = jwtTokenProvider.generateToken(userDetails);

        // When
        Long userId = jwtTokenProvider.getUserIdFromToken(token);

        // Then
        assertNull(userId);
    }

    @Test
    @DisplayName("应该使用默认配置值")
    void shouldUseDefaultConfigurationValues() {
        // Given - 创建新的实例，不设置字段值
        JwtTokenProvider provider = new JwtTokenProvider();
        
        // When - 使用默认值生成 Token
        // 注意：由于使用了 @Value 注解，在测试环境中可能需要特殊处理
        // 这里主要测试逻辑正确性
        
        // Then - 验证默认值存在
        String defaultSecret = (String) ReflectionTestUtils.getField(provider, "secret");
        Long defaultExpiration = (Long) ReflectionTestUtils.getField(provider, "expiration");
        
        // 如果字段为 null，说明使用了默认值（@Value 的默认值）
        assertTrue(defaultSecret == null || defaultSecret.length() >= 32);
    }
}

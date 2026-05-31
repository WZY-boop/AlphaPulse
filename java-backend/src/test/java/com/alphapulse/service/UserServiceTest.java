package com.alphapulse.service;

import com.alphapulse.common.exception.BusinessException;
import com.alphapulse.common.exception.ErrorCode;
import com.alphapulse.common.security.JwtTokenProvider;
import com.alphapulse.domain.user.User;
import com.alphapulse.domain.user.UserRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.crypto.password.PasswordEncoder;

import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class UserServiceTest {

    @Mock
    private UserRepository userRepository;

    @Mock
    private PasswordEncoder passwordEncoder;

    @Mock
    private JwtTokenProvider jwtTokenProvider;

    @InjectMocks
    private UserService userService;

    private User testUser;

    @BeforeEach
    void setUp() {
        testUser = new User();
        testUser.setId(1L);
        testUser.setUsername("testuser");
        testUser.setEmail("test@example.com");
        testUser.setPasswordHash("encoded_password");
    }

    @Test
    void testRegisterSuccess() {
        // Given
        String username = "testuser";
        String email = "test@example.com";
        String password = "password123";
        when(userRepository.existsByUsername(username)).thenReturn(false);
        when(userRepository.existsByEmail(email)).thenReturn(false);
        when(passwordEncoder.encode(password)).thenReturn("encoded_password");
        when(userRepository.save(any(User.class))).thenReturn(testUser);

        // When
        User result = userService.register(username, email, password);

        // Then
        assertNotNull(result);
        assertEquals(username, result.getUsername());
        assertEquals(email, result.getEmail());
        verify(userRepository, times(1)).existsByUsername(username);
        verify(userRepository, times(1)).existsByEmail(email);
        verify(passwordEncoder, times(1)).encode(password);
        verify(userRepository, times(1)).save(any(User.class));
    }

    @Test
    void testRegisterUsernameExists() {
        // Given
        String username = "testuser";
        String email = "test@example.com";
        String password = "password123";
        when(userRepository.existsByUsername(username)).thenReturn(true);

        // When & Then
        BusinessException exception = assertThrows(BusinessException.class, 
            () -> userService.register(username, email, password));
        assertEquals(ErrorCode.USER_ALREADY_EXISTS, exception.getErrorCode());
        verify(userRepository, times(1)).existsByUsername(username);
        verify(userRepository, never()).existsByEmail(any());
        verify(userRepository, never()).save(any(User.class));
    }

    @Test
    void testRegisterEmailExists() {
        // Given
        String username = "testuser";
        String email = "test@example.com";
        String password = "password123";
        when(userRepository.existsByUsername(username)).thenReturn(false);
        when(userRepository.existsByEmail(email)).thenReturn(true);

        // When & Then
        BusinessException exception = assertThrows(BusinessException.class, 
            () -> userService.register(username, email, password));
        assertEquals(ErrorCode.USER_ALREADY_EXISTS, exception.getErrorCode());
        verify(userRepository, times(1)).existsByUsername(username);
        verify(userRepository, times(1)).existsByEmail(email);
        verify(userRepository, never()).save(any(User.class));
    }

    @Test
    void testLoginSuccess() {
        // Given
        String username = "testuser";
        String password = "password123";
        when(userRepository.findByUsername(username)).thenReturn(Optional.of(testUser));
        when(passwordEncoder.matches(password, testUser.getPasswordHash())).thenReturn(true);

        // When
        Optional<User> result = userService.login(username, password);

        // Then
        assertTrue(result.isPresent());
        assertEquals(testUser.getId(), result.get().getId());
        verify(userRepository, times(1)).findByUsername(username);
        verify(passwordEncoder, times(1)).matches(password, testUser.getPasswordHash());
    }

    @Test
    void testLoginUserNotFound() {
        // Given
        String username = "nonexistent";
        String password = "password123";
        when(userRepository.findByUsername(username)).thenReturn(Optional.empty());

        // When & Then
        BusinessException exception = assertThrows(BusinessException.class, 
            () -> userService.login(username, password));
        assertEquals(ErrorCode.USER_NOT_FOUND, exception.getErrorCode());
        verify(userRepository, times(1)).findByUsername(username);
        verify(passwordEncoder, never()).matches(any(), any());
    }

    @Test
    void testLoginPasswordIncorrect() {
        // Given
        String username = "testuser";
        String password = "wrongpassword";
        when(userRepository.findByUsername(username)).thenReturn(Optional.of(testUser));
        when(passwordEncoder.matches(password, testUser.getPasswordHash())).thenReturn(false);

        // When & Then
        BusinessException exception = assertThrows(BusinessException.class, 
            () -> userService.login(username, password));
        assertEquals(ErrorCode.PASSWORD_INCORRECT, exception.getErrorCode());
        verify(userRepository, times(1)).findByUsername(username);
        verify(passwordEncoder, times(1)).matches(password, testUser.getPasswordHash());
    }

    @Test
    void testFindById() {
        // Given
        Long id = 1L;
        when(userRepository.findById(id)).thenReturn(Optional.of(testUser));

        // When
        Optional<User> result = userService.findById(id);

        // Then
        assertTrue(result.isPresent());
        assertEquals(testUser.getId(), result.get().getId());
        verify(userRepository, times(1)).findById(id);
    }

    @Test
    void testFindByUsername() {
        // Given
        String username = "testuser";
        when(userRepository.findByUsername(username)).thenReturn(Optional.of(testUser));

        // When
        Optional<User> result = userService.findByUsername(username);

        // Then
        assertTrue(result.isPresent());
        assertEquals(testUser.getUsername(), result.get().getUsername());
        verify(userRepository, times(1)).findByUsername(username);
    }

    @Test
    void testGenerateToken() {
        // Given
        String token = "test_token";
        when(jwtTokenProvider.generateToken(testUser.getUsername(), testUser.getId())).thenReturn(token);

        // When
        String result = userService.generateToken(testUser);

        // Then
        assertEquals(token, result);
        verify(jwtTokenProvider, times(1)).generateToken(testUser.getUsername(), testUser.getId());
    }
}

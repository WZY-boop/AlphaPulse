package com.alphapulse.service;

import com.alphapulse.common.exception.BusinessException;
import com.alphapulse.common.exception.ErrorCode;
import com.alphapulse.common.security.JwtTokenProvider;
import com.alphapulse.domain.user.User;
import com.alphapulse.domain.user.UserRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Optional;

import static com.alphapulse.common.logging.LogFields.requestId;
import static com.alphapulse.common.logging.LogFields.resourceId;
import static com.alphapulse.common.logging.LogFields.result;
import static com.alphapulse.common.logging.LogFields.userId;

@Slf4j
@Service
@RequiredArgsConstructor
public class UserService {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtTokenProvider jwtTokenProvider;

    @Transactional
    public User register(String username, String email, String password) {
        if (username == null || username.trim().isEmpty()) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.user.username_required");
        }
        if (email == null || email.trim().isEmpty()) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.user.email_required");
        }
        if (password == null || password.isEmpty()) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.user.password_required");
        }
        if (password.length() < 6) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.user.password_too_short");
        }

        username = username.trim();
        email = email.trim().toLowerCase();

        log.info(
            "event=user.register requestId={} userId={} resourceId={} result={} email={}",
            requestId(),
            userId(),
            resourceId(username),
            result("attempt"),
            email
        );

        if (userRepository.existsByUsername(username)) {
            log.warn(
                "event=user.register requestId={} userId={} resourceId={} result={} reason=duplicate_username",
                requestId(),
                userId(),
                resourceId(username),
                result("failed")
            );
            throw new BusinessException(ErrorCode.USER_ALREADY_EXISTS);
        }

        if (userRepository.existsByEmail(email)) {
            log.warn(
                "event=user.register requestId={} userId={} resourceId={} result={} reason=duplicate_email email={}",
                requestId(),
                userId(),
                resourceId(username),
                result("failed"),
                email
            );
            throw new BusinessException(ErrorCode.USER_ALREADY_EXISTS, "error.user.email_exists");
        }

        User user = new User();
        user.setUsername(username);
        user.setEmail(email);
        user.setPasswordHash(passwordEncoder.encode(password));

        User savedUser = userRepository.save(user);
        log.info(
            "event=user.register requestId={} userId={} resourceId={} result={} username={} email={}",
            requestId(),
            userId(savedUser.getId()),
            resourceId(savedUser.getId()),
            result("success"),
            savedUser.getUsername(),
            savedUser.getEmail()
        );
        return savedUser;
    }

    public Optional<User> login(String username, String password) {
        if (username == null || username.trim().isEmpty()) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.user.username_required");
        }
        if (password == null || password.isEmpty()) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.user.password_required");
        }

        username = username.trim();
        log.info(
            "event=user.login requestId={} userId={} resourceId={} result={}",
            requestId(),
            userId(),
            resourceId(username),
            result("attempt")
        );

        Optional<User> userOpt = userRepository.findByUsername(username);
        if (userOpt.isEmpty()) {
            log.warn(
                "event=user.login requestId={} userId={} resourceId={} result={} reason=user_not_found",
                requestId(),
                userId(),
                resourceId(username),
                result("failed")
            );
            throw new BusinessException(ErrorCode.USER_NOT_FOUND);
        }

        User user = userOpt.get();
        if (user.getPasswordHash() == null) {
            log.error(
                "event=user.login requestId={} userId={} resourceId={} result={} reason=invalid_password_hash",
                requestId(),
                userId(user.getId()),
                resourceId(user.getId()),
                result("failed")
            );
            throw new BusinessException(ErrorCode.INTERNAL_ERROR, "error.user.data_invalid");
        }

        if (!passwordEncoder.matches(password, user.getPasswordHash())) {
            log.warn(
                "event=user.login requestId={} userId={} resourceId={} result={} reason=password_incorrect",
                requestId(),
                userId(user.getId()),
                resourceId(user.getId()),
                result("failed")
            );
            throw new BusinessException(ErrorCode.PASSWORD_INCORRECT);
        }

        log.info(
            "event=user.login requestId={} userId={} resourceId={} result={} username={}",
            requestId(),
            userId(user.getId()),
            resourceId(user.getId()),
            result("success"),
            user.getUsername()
        );
        return Optional.of(user);
    }

    public Optional<User> findById(Long id) {
        if (id == null) {
            return Optional.empty();
        }
        return userRepository.findById(id);
    }

    public Optional<User> findByUsername(String username) {
        if (username == null || username.trim().isEmpty()) {
            return Optional.empty();
        }
        return userRepository.findByUsername(username.trim());
    }

    public String generateToken(User user) {
        if (user == null) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.user.null");
        }
        if (user.getUsername() == null) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.user.username_null");
        }
        if (user.getId() == null) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "error.user.id_null");
        }
        return jwtTokenProvider.generateToken(user.getUsername(), user.getId());
    }
}

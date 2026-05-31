package com.alphapulse.controller;

import com.alphapulse.common.annotation.RateLimit;
import com.alphapulse.common.dto.ApiResponse;
import com.alphapulse.common.dto.LoginResponse;
import com.alphapulse.common.exception.BusinessException;
import com.alphapulse.common.exception.ErrorCode;
import com.alphapulse.common.security.SecurityUtils;
import com.alphapulse.domain.user.User;
import com.alphapulse.service.UserService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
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

import java.util.Optional;

import static com.alphapulse.common.logging.LogFields.requestId;
import static com.alphapulse.common.logging.LogFields.resourceId;
import static com.alphapulse.common.logging.LogFields.result;
import static com.alphapulse.common.logging.LogFields.userId;

@Slf4j
@RestController
@RequestMapping("/api/users")
@RequiredArgsConstructor
public class UserController {

    private final UserService userService;

    @PostMapping("/register")
    @RateLimit(capacity = 5, rate = 5, timeUnit = 60, keyType = RateLimit.KeyType.IP)
    public ApiResponse<User> register(@Valid @RequestBody RegisterRequest request) {
        User user = userService.register(
            request.getUsername(),
            request.getEmail(),
            request.getPassword()
        );

        log.info(
            "event=user.api.register requestId={} userId={} resourceId={} result={} username={}",
            requestId(),
            userId(user.getId()),
            resourceId(user.getId()),
            result("success"),
            user.getUsername()
        );
        return ApiResponse.success(user);
    }

    @PostMapping("/login")
    @RateLimit(capacity = 5, rate = 5, timeUnit = 60, keyType = RateLimit.KeyType.IP)
    public ApiResponse<LoginResponse> login(@Valid @RequestBody LoginRequest request) {
        Optional<User> userOpt = userService.login(
            request.getUsername(),
            request.getPassword()
        );

        if (userOpt.isEmpty()) {
            throw new BusinessException(ErrorCode.USER_NOT_FOUND);
        }

        User user = userOpt.get();
        String token = userService.generateToken(user);
        LoginResponse loginResponse = new LoginResponse(token, user);

        log.info(
            "event=user.api.login requestId={} userId={} resourceId={} result={} username={}",
            requestId(),
            userId(user.getId()),
            resourceId(user.getId()),
            result("success"),
            user.getUsername()
        );
        return ApiResponse.success(loginResponse);
    }

    @GetMapping("/me")
    public ApiResponse<User> getCurrentUser() {
        String username = SecurityUtils.getCurrentUsername();
        if (username == null) {
            throw new BusinessException(ErrorCode.UNAUTHORIZED);
        }

        Optional<User> userOpt = userService.findByUsername(username);
        if (userOpt.isEmpty()) {
            throw new BusinessException(ErrorCode.USER_NOT_FOUND);
        }

        User user = userOpt.get();
        log.info(
            "event=user.api.me requestId={} userId={} resourceId={} result={} username={}",
            requestId(),
            userId(user.getId()),
            resourceId(user.getId()),
            result("success"),
            user.getUsername()
        );
        return ApiResponse.success(user);
    }

    @GetMapping("/{id}")
    public ApiResponse<User> getUser(@PathVariable Long id) {
        Long currentUserId = SecurityUtils.getCurrentUserIdOrThrow();
        if (!currentUserId.equals(id)) {
            log.warn(
                "event=user.api.get requestId={} userId={} resourceId={} result={} reason=cross_user_access",
                requestId(),
                userId(currentUserId),
                resourceId(id),
                result("denied")
            );
            throw new AccessDeniedException("error.permission.user_profile_denied");
        }

        Optional<User> userOpt = userService.findById(currentUserId);
        if (userOpt.isEmpty()) {
            throw new BusinessException(ErrorCode.USER_NOT_FOUND);
        }

        User user = userOpt.get();
        log.info(
            "event=user.api.get requestId={} userId={} resourceId={} result={} username={}",
            requestId(),
            userId(currentUserId),
            resourceId(currentUserId),
            result("success"),
            user.getUsername()
        );
        return ApiResponse.success(user);
    }

    @Data
    static class RegisterRequest {
        @NotBlank(message = "{validation.username.required}")
        @Size(min = 3, max = 50, message = "{validation.username.length}")
        private String username;

        @NotBlank(message = "{validation.email.required}")
        @Email(message = "{validation.email.invalid}")
        @Size(max = 100, message = "{validation.email.length}")
        private String email;

        @NotBlank(message = "{validation.password.required}")
        @Size(min = 6, max = 100, message = "{validation.password.length}")
        private String password;
    }

    @Data
    static class LoginRequest {
        @NotBlank(message = "{validation.username.required}")
        private String username;

        @NotBlank(message = "{validation.password.required}")
        private String password;
    }
}

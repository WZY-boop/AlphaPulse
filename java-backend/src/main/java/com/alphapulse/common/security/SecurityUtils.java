package com.alphapulse.common.security;

import com.alphapulse.common.exception.BusinessException;
import com.alphapulse.common.exception.ErrorCode;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;

public class SecurityUtils {

    /**
     * 获取当前登录用户名。
     */
    public static String getCurrentUsername() {
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        if (authentication != null
            && authentication.isAuthenticated()
            && authentication.getName() != null
            && !"anonymousUser".equals(authentication.getName())) {
            return authentication.getName();
        }
        return null;
    }

    /**
     * 从认证详情中提取当前用户 ID。
     */
    public static Long getCurrentUserId() {
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        if (authentication != null && authentication.getDetails() instanceof JwtAuthenticationFilter.UserDetailsImpl) {
            JwtAuthenticationFilter.UserDetailsImpl userDetails =
                (JwtAuthenticationFilter.UserDetailsImpl) authentication.getDetails();
            return userDetails.getUserId();
        }
        return null;
    }

    /**
     * 获取当前用户 ID，若不存在则抛出未授权异常。
     */
    public static Long getCurrentUserIdOrThrow() {
        Long userId = getCurrentUserId();
        if (userId == null) {
            throw new BusinessException(ErrorCode.UNAUTHORIZED);
        }
        return userId;
    }
}
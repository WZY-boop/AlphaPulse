package com.alphapulse.common.logging;

import org.slf4j.MDC;

public final class LogFields {

    public static final String UNKNOWN = "unknown";

    private LogFields() {
    }

    public static String requestId() {
        return safe(MDC.get("requestId"));
    }

    public static String userId() {
        return safe(MDC.get("userId"));
    }

    public static String userId(Long userId) {
        return userId != null ? String.valueOf(userId) : userId();
    }

    public static String resourceId(Object resourceId) {
        return resourceId != null ? String.valueOf(resourceId) : UNKNOWN;
    }

    public static String result(String result) {
        return safe(result);
    }

    private static String safe(String value) {
        return (value == null || value.isBlank()) ? UNKNOWN : value;
    }
}

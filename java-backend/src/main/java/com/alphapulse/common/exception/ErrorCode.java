package com.alphapulse.common.exception;

/**
 * Unified error code definitions.
 */
public enum ErrorCode {

    // Generic errors (1000-1999)
    SUCCESS(200, "error.success"),
    INTERNAL_ERROR(1000, "error.internal"),
    INVALID_PARAMETER(1001, "error.invalid_parameter"),
    MISSING_PARAMETER(1002, "error.missing_parameter"),
    INVALID_FORMAT(1003, "error.invalid_format"),

    // Authentication/authorization errors (2000-2999)
    UNAUTHORIZED(2000, "error.unauthorized"),
    TOKEN_INVALID(2001, "error.token_invalid"),
    TOKEN_MISSING(2002, "error.token_missing"),
    TOKEN_EXPIRED(2003, "error.token_expired"),
    LOGIN_FAILED(2004, "error.login_failed"),
    USER_NOT_FOUND(2005, "error.user_not_found"),
    USER_ALREADY_EXISTS(2006, "error.user_already_exists"),
    PASSWORD_INCORRECT(2007, "error.password_incorrect"),
    ACCOUNT_DISABLED(2008, "error.account_disabled"),

    // Business errors (3000-3999)
    STOCK_NOT_FOUND(3000, "error.stock_not_found"),
    STOCK_CODE_INVALID(3001, "error.stock_code_invalid"),
    STRATEGY_NOT_FOUND(3002, "error.strategy_not_found"),
    STRATEGY_INVALID(3003, "error.strategy_invalid"),
    BACKTEST_FAILED(3004, "error.backtest_failed"),
    BACKTEST_PARAMS_INVALID(3005, "error.backtest_params_invalid"),
    DATA_NOT_FOUND(3006, "error.data_not_found"),
    DATA_FETCH_FAILED(3007, "error.data_fetch_failed"),
    INDICATOR_CALC_FAILED(3008, "error.indicator_calc_failed"),

    // Data access errors (4000-4999)
    DATABASE_ERROR(4000, "error.database"),
    DATA_ACCESS_ERROR(4001, "error.data_access"),
    CONSTRAINT_VIOLATION(4002, "error.constraint_violation"),
    DUPLICATE_KEY(4003, "error.duplicate_key"),

    // External service errors (5000-5999)
    EXTERNAL_SERVICE_ERROR(5000, "error.external_service"),
    QUANT_ENGINE_ERROR(5001, "error.quant_engine"),
    QUANT_ENGINE_TIMEOUT(5002, "error.quant_engine_timeout"),
    QUANT_ENGINE_UNAVAILABLE(5003, "error.quant_engine_unavailable"),

    // Rate limit errors (6000-6999)
    RATE_LIMIT_EXCEEDED(6000, "error.rate_limit_exceeded"),

    // File errors (7000-7999)
    FILE_NOT_FOUND(7000, "error.file_not_found"),
    FILE_UPLOAD_FAILED(7001, "error.file_upload_failed"),
    FILE_DOWNLOAD_FAILED(7002, "error.file_download_failed"),
    FILE_SIZE_EXCEEDED(7003, "error.file_size_exceeded"),
    FILE_TYPE_INVALID(7004, "error.file_type_invalid");

    private final int code;
    private final String messageKey;

    ErrorCode(int code, String messageKey) {
        this.code = code;
        this.messageKey = messageKey;
    }

    public int getCode() {
        return code;
    }

    public String getMessageKey() {
        return messageKey;
    }

    /**
     * Kept for backward compatibility with existing call sites.
     */
    public String getMessage() {
        return messageKey;
    }

    public static ErrorCode fromCode(int code) {
        for (ErrorCode errorCode : values()) {
            if (errorCode.code == code) {
                return errorCode;
            }
        }
        return INTERNAL_ERROR;
    }
}
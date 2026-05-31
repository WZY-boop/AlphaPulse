package com.alphapulse.common.exception;

import lombok.Getter;

/**
 * Business exception with stable error code and localized message key.
 */
@Getter
public class BusinessException extends RuntimeException {

    private final ErrorCode errorCode;
    private final Object[] args;

    public BusinessException(ErrorCode errorCode) {
        this(errorCode, errorCode.getMessageKey());
    }

    public BusinessException(ErrorCode errorCode, String messageKey) {
        this(errorCode, messageKey, (Object[]) null);
    }

    public BusinessException(ErrorCode errorCode, String messageKey, Object... args) {
        super(messageKey);
        this.errorCode = errorCode;
        this.args = args;
    }

    public BusinessException(ErrorCode errorCode, String messageKey, Throwable cause) {
        super(messageKey, cause);
        this.errorCode = errorCode;
        this.args = null;
    }

    public BusinessException(ErrorCode errorCode, Throwable cause) {
        super(errorCode.getMessageKey(), cause);
        this.errorCode = errorCode;
        this.args = null;
    }

    public int getCode() {
        return errorCode.getCode();
    }
}
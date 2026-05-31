package com.alphapulse.common.exception;

import com.alphapulse.common.dto.ApiResponse;
import jakarta.validation.ConstraintViolation;
import jakarta.validation.ConstraintViolationException;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.context.MessageSource;
import org.springframework.context.NoSuchMessageException;
import org.springframework.context.i18n.LocaleContextHolder;
import org.springframework.http.HttpStatus;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.authentication.BadCredentialsException;
import org.springframework.security.core.AuthenticationException;
import org.springframework.validation.BindException;
import org.springframework.validation.FieldError;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.MissingServletRequestParameterException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;

import java.util.stream.Collectors;

import static com.alphapulse.common.logging.LogFields.requestId;
import static com.alphapulse.common.logging.LogFields.resourceId;
import static com.alphapulse.common.logging.LogFields.result;
import static com.alphapulse.common.logging.LogFields.userId;

@Slf4j
@RestControllerAdvice
@RequiredArgsConstructor
public class GlobalExceptionHandler {

    private final MessageSource messageSource;

    @ExceptionHandler(BusinessException.class)
    @ResponseStatus(HttpStatus.OK)
    public ApiResponse<Object> handleBusinessException(BusinessException e) {
        String localizedMessage = localizedBusinessMessage(e);

        log.warn(
            "event=exception.business requestId={} userId={} resourceId={} result={} code={} message={}",
            requestId(),
            userId(),
            resourceId(e.getClass().getSimpleName()),
            result("failed"),
            e.getCode(),
            localizedMessage,
            e
        );
        return ApiResponse.error(e.getCode(), localizedMessage);
    }

    @ExceptionHandler({AuthenticationException.class, BadCredentialsException.class})
    @ResponseStatus(HttpStatus.UNAUTHORIZED)
    public ApiResponse<Object> handleAuthenticationException(AuthenticationException e) {
        String localizedMessage = resolve("error.unauthorized");

        log.warn(
            "event=exception.authentication requestId={} userId={} resourceId={} result={} message={}",
            requestId(),
            userId(),
            resourceId("authentication"),
            result("failed"),
            localizedMessage,
            e
        );
        return ApiResponse.error(ErrorCode.UNAUTHORIZED.getCode(), localizedMessage);
    }

    @ExceptionHandler(AccessDeniedException.class)
    @ResponseStatus(HttpStatus.FORBIDDEN)
    public ApiResponse<Object> handleAccessDeniedException(AccessDeniedException e) {
        String localizedMessage = resolveOrDefault(e.getMessage(), "error.permission_denied");

        log.warn(
            "event=exception.access_denied requestId={} userId={} resourceId={} result={} message={}",
            requestId(),
            userId(),
            resourceId("authorization"),
            result("denied"),
            localizedMessage,
            e
        );
        return ApiResponse.error(ErrorCode.UNAUTHORIZED.getCode(), localizedMessage);
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    public ApiResponse<Object> handleMethodArgumentNotValidException(MethodArgumentNotValidException e) {
        String errorMessage = e.getBindingResult().getFieldErrors().stream()
            .map(error -> String.format("%s: %s", error.getField(), error.getDefaultMessage()))
            .collect(Collectors.joining("; "));

        log.warn(
            "event=exception.validation requestId={} userId={} resourceId={} result={} message={}",
            requestId(),
            userId(),
            resourceId("validation"),
            result("failed"),
            errorMessage,
            e
        );

        String localized = resolve("error.invalid_parameter") + ": " + errorMessage;
        return ApiResponse.error(ErrorCode.INVALID_PARAMETER.getCode(), localized);
    }

    @ExceptionHandler(BindException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    public ApiResponse<Object> handleBindException(BindException e) {
        String errorMessage = e.getBindingResult().getFieldErrors().stream()
            .map(FieldError::getDefaultMessage)
            .collect(Collectors.joining("; "));

        log.warn(
            "event=exception.bind requestId={} userId={} resourceId={} result={} message={}",
            requestId(),
            userId(),
            resourceId("binding"),
            result("failed"),
            errorMessage,
            e
        );

        String localized = resolve("error.invalid_parameter") + ": " + errorMessage;
        return ApiResponse.error(ErrorCode.INVALID_PARAMETER.getCode(), localized);
    }

    @ExceptionHandler(MissingServletRequestParameterException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    public ApiResponse<Object> handleMissingServletRequestParameterException(MissingServletRequestParameterException e) {
        log.warn(
            "event=exception.missing_parameter requestId={} userId={} resourceId={} result={} parameter={}",
            requestId(),
            userId(),
            resourceId(e.getParameterName()),
            result("failed"),
            e.getParameterName(),
            e
        );

        String localized = resolve("error.missing_parameter") + ": " + e.getParameterName();
        return ApiResponse.error(ErrorCode.MISSING_PARAMETER.getCode(), localized);
    }

    @ExceptionHandler(MethodArgumentTypeMismatchException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    public ApiResponse<Object> handleMethodArgumentTypeMismatchException(MethodArgumentTypeMismatchException e) {
        String requiredType = e.getRequiredType() != null ? e.getRequiredType().getSimpleName() : "unknown";

        log.warn(
            "event=exception.type_mismatch requestId={} userId={} resourceId={} result={} parameter={} value={} requiredType={}",
            requestId(),
            userId(),
            resourceId(e.getName()),
            result("failed"),
            e.getName(),
            e.getValue(),
            requiredType,
            e
        );

        String localized = resolve("error.parameter.type_mismatch", e.getName(), requiredType);
        return ApiResponse.error(ErrorCode.INVALID_PARAMETER.getCode(), localized);
    }

    @ExceptionHandler(HttpMessageNotReadableException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    public ApiResponse<Object> handleHttpMessageNotReadableException(HttpMessageNotReadableException e) {
        log.warn(
            "event=exception.message_not_readable requestId={} userId={} resourceId={} result={} message={}",
            requestId(),
            userId(),
            resourceId("request_body"),
            result("failed"),
            e.getMessage(),
            e
        );

        String localized = resolve("error.invalid_format") + ": " + e.getMostSpecificCause().getMessage();
        return ApiResponse.error(ErrorCode.INVALID_FORMAT.getCode(), localized);
    }

    @ExceptionHandler(ConstraintViolationException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    public ApiResponse<Object> handleConstraintViolationException(ConstraintViolationException e) {
        String errorMessage = e.getConstraintViolations().stream()
            .map(ConstraintViolation::getMessage)
            .collect(Collectors.joining("; "));

        log.warn(
            "event=exception.constraint_violation requestId={} userId={} resourceId={} result={} message={}",
            requestId(),
            userId(),
            resourceId("constraint"),
            result("failed"),
            errorMessage,
            e
        );

        String localized = resolve("error.invalid_parameter") + ": " + errorMessage;
        return ApiResponse.error(ErrorCode.INVALID_PARAMETER.getCode(), localized);
    }

    @ExceptionHandler(Exception.class)
    @ResponseStatus(HttpStatus.INTERNAL_SERVER_ERROR)
    public ApiResponse<Object> handleException(Exception e) {
        String localizedMessage = resolve("error.internal");

        log.error(
            "event=exception.unhandled requestId={} userId={} resourceId={} result={} message={}",
            requestId(),
            userId(),
            resourceId(e.getClass().getSimpleName()),
            result("failed"),
            localizedMessage,
            e
        );
        return ApiResponse.error(ErrorCode.INTERNAL_ERROR.getCode(), localizedMessage);
    }

    private String localizedBusinessMessage(BusinessException e) {
        String resolved = resolveIfPresent(e.getMessage(), e.getArgs());
        if (resolved != null) {
            return resolved;
        }
        return resolve(e.getErrorCode().getMessageKey(), e.getArgs());
    }

    private String resolve(String messageKey, Object... args) {
        return messageSource.getMessage(messageKey, args, messageKey, LocaleContextHolder.getLocale());
    }

    private String resolveIfPresent(String messageKey, Object... args) {
        if (messageKey == null || messageKey.isBlank()) {
            return null;
        }
        try {
            return messageSource.getMessage(messageKey, args, LocaleContextHolder.getLocale());
        } catch (NoSuchMessageException ex) {
            return null;
        }
    }

    private String resolveOrDefault(String messageKey, String defaultKey, Object... args) {
        String resolved = resolveIfPresent(messageKey, args);
        if (resolved != null) {
            return resolved;
        }
        return resolve(defaultKey, args);
    }
}

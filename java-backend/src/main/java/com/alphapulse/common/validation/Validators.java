package com.alphapulse.common.validation;

import com.alphapulse.common.exception.BusinessException;
import com.alphapulse.common.exception.ErrorCode;

import java.time.LocalDate;
import java.util.regex.Pattern;

/**
 * Generic input validators used in service/controller defensive checks.
 */
public final class Validators {

    private static final Pattern STOCK_CODE_PATTERN = Pattern.compile("^[0-9]{6}$");
    private static final Pattern SAFE_TEXT_PATTERN = Pattern.compile("^[^<>]*$");

    private Validators() {
    }

    public static void validateStockCode(String symbol, String fieldName) {
        if (symbol == null || symbol.isBlank()) {
            throw new BusinessException(ErrorCode.STOCK_CODE_INVALID, "validation.required", fieldName);
        }

        String trimmed = symbol.trim();
        if (!STOCK_CODE_PATTERN.matcher(trimmed).matches()) {
            throw new BusinessException(
                ErrorCode.STOCK_CODE_INVALID,
                "validation.stock_code.invalid",
                fieldName
            );
        }
    }

    public static String validateSafeText(String value, String fieldName, int maxLength) {
        if (value == null) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "validation.required", fieldName);
        }

        String trimmed = value.trim();
        if (trimmed.isEmpty()) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "validation.required", fieldName);
        }

        if (trimmed.length() > maxLength) {
            throw new BusinessException(
                ErrorCode.INVALID_PARAMETER,
                "validation.length.max",
                fieldName,
                maxLength
            );
        }

        if (!SAFE_TEXT_PATTERN.matcher(trimmed).matches()) {
            throw new BusinessException(
                ErrorCode.INVALID_PARAMETER,
                "validation.safe_text.no_html",
                fieldName
            );
        }

        return trimmed;
    }

    public static void validateDateRange(LocalDate start, LocalDate end, String fieldName) {
        if (start == null || end == null) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "validation.date_range.required", fieldName);
        }

        if (end.isBefore(start)) {
            throw new BusinessException(ErrorCode.INVALID_PARAMETER, "validation.date_range.invalid", fieldName);
        }
    }
}
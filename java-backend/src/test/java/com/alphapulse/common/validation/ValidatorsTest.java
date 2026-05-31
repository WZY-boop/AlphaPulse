package com.alphapulse.common.validation;

import com.alphapulse.common.exception.BusinessException;
import com.alphapulse.common.exception.ErrorCode;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import java.time.LocalDate;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

@DisplayName("Validators utility tests")
class ValidatorsTest {

    @Test
    @DisplayName("valid stock code should pass")
    void shouldValidateValidStockCode() {
        assertDoesNotThrow(() -> Validators.validateStockCode("000001", "股票代码"));
    }

    @Test
    @DisplayName("invalid stock code should throw business exception")
    void shouldRejectInvalidStockCode() {
        BusinessException ex = assertThrows(
            BusinessException.class,
            () -> Validators.validateStockCode("ABC001", "股票代码")
        );
        assertEquals(ErrorCode.STOCK_CODE_INVALID, ex.getErrorCode());
        assertEquals("validation.stock_code.invalid", ex.getMessage());
    }

    @Test
    @DisplayName("safe text should pass and return trimmed value")
    void shouldValidateSafeText() {
        String result = Validators.validateSafeText("  我的策略  ", "策略名称", 20);
        assertEquals("我的策略", result);
    }

    @Test
    @DisplayName("text with HTML should be rejected")
    void shouldRejectTextWithHtmlTags() {
        BusinessException ex = assertThrows(
            BusinessException.class,
            () -> Validators.validateSafeText("<script>alert(1)</script>", "策略名称", 100)
        );
        assertEquals(ErrorCode.INVALID_PARAMETER, ex.getErrorCode());
        assertEquals("validation.safe_text.no_html", ex.getMessage());
    }

    @Test
    @DisplayName("invalid date range should throw business exception")
    void shouldRejectInvalidDateRange() {
        LocalDate start = LocalDate.of(2023, 2, 1);
        LocalDate end = LocalDate.of(2023, 1, 1);

        BusinessException ex = assertThrows(
            BusinessException.class,
            () -> Validators.validateDateRange(start, end, "回测日期")
        );
        assertEquals(ErrorCode.INVALID_PARAMETER, ex.getErrorCode());
        assertEquals("validation.date_range.invalid", ex.getMessage());
    }

    @Test
    @DisplayName("valid date range should pass")
    void shouldValidateValidDateRange() {
        LocalDate start = LocalDate.of(2023, 1, 1);
        LocalDate end = LocalDate.of(2023, 1, 31);

        assertDoesNotThrow(() -> Validators.validateDateRange(start, end, "回测日期"));
    }
}
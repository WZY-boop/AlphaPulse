package com.alphapulse.client;

import com.alphapulse.common.dto.PriceDataResponse;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.Collections;

import static com.alphapulse.common.logging.LogFields.requestId;
import static com.alphapulse.common.logging.LogFields.resourceId;
import static com.alphapulse.common.logging.LogFields.result;
import static com.alphapulse.common.logging.LogFields.userId;

@Slf4j
@Component
public class QuantEngineClientFallback implements QuantEngineClient {

    @Override
    public PriceDataResponse getPrices(String symbol, String start, String end) {
        log.warn(
            "event=quant_engine.fallback requestId={} userId={} resourceId={} result={} start={} end={}",
            requestId(),
            userId(),
            resourceId(symbol),
            result("degraded"),
            start,
            end
        );

        if (symbol == null || symbol.trim().isEmpty()) {
            log.error(
                "event=quant_engine.fallback requestId={} userId={} resourceId={} result={} reason=empty_symbol",
                requestId(),
                userId(),
                resourceId("symbol"),
                result("failed")
            );
            symbol = "UNKNOWN";
        }

        PriceDataResponse response = new PriceDataResponse();
        response.setSymbol(symbol);

        try {
            if (start != null && !start.trim().isEmpty()) {
                response.setStart(LocalDate.parse(start));
            } else {
                response.setStart(LocalDate.now());
            }
        } catch (DateTimeParseException e) {
            log.warn(
                "event=quant_engine.fallback requestId={} userId={} resourceId={} result={} reason=start_parse_failed message={}",
                requestId(),
                userId(),
                resourceId(symbol),
                result("degraded"),
                e.getMessage()
            );
            response.setStart(LocalDate.now());
        }

        try {
            if (end != null && !end.trim().isEmpty()) {
                response.setEnd(LocalDate.parse(end));
            } else {
                response.setEnd(LocalDate.now());
            }
        } catch (DateTimeParseException e) {
            log.warn(
                "event=quant_engine.fallback requestId={} userId={} resourceId={} result={} reason=end_parse_failed message={}",
                requestId(),
                userId(),
                resourceId(symbol),
                result("degraded"),
                e.getMessage()
            );
            response.setEnd(LocalDate.now());
        }

        response.setCount(0);
        response.setData(Collections.emptyList());

        return response;
    }
}

package com.alphapulse.common.interceptor;

import io.micrometer.core.instrument.Counter;
import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;
import org.springframework.web.servlet.HandlerInterceptor;

import static com.alphapulse.common.logging.LogFields.requestId;
import static com.alphapulse.common.logging.LogFields.resourceId;
import static com.alphapulse.common.logging.LogFields.result;
import static com.alphapulse.common.logging.LogFields.userId;

@Slf4j
@Component
public class MetricsInterceptor implements HandlerInterceptor {

    private static final String TIMER_ATTRIBUTE = "metrics.timer";

    private final MeterRegistry meterRegistry;

    public MetricsInterceptor(@Autowired(required = false) MeterRegistry meterRegistry) {
        if (meterRegistry != null) {
            this.meterRegistry = meterRegistry;
            return;
        }

        log.warn(
            "event=metrics.registry requestId={} userId={} resourceId={} result={} registryType=SimpleMeterRegistry",
            requestId(),
            userId(),
            resourceId("meter_registry"),
            result("fallback")
        );
        this.meterRegistry = new SimpleMeterRegistry();
    }

    @Override
    public boolean preHandle(HttpServletRequest request, HttpServletResponse response, Object handler) {
        Timer.Sample sample = Timer.start(meterRegistry);
        request.setAttribute(TIMER_ATTRIBUTE, sample);
        return true;
    }

    @Override
    public void afterCompletion(HttpServletRequest request, HttpServletResponse response, Object handler, Exception ex) {
        Timer.Sample sample = (Timer.Sample) request.getAttribute(TIMER_ATTRIBUTE);
        if (sample == null) {
            return;
        }

        String method = request.getMethod();
        String endpoint = normalizeEndpoint(request);
        int statusCode = response.getStatus();

        Counter.builder("alphapulse.api.requests.total")
            .tag("method", method)
            .tag("endpoint", endpoint)
            .tag("status", String.valueOf(statusCode))
            .tag("application", "alphapulse-backend")
            .register(meterRegistry)
            .increment();

        sample.stop(
            Timer.builder("alphapulse.api.response.time")
                .tag("method", method)
                .tag("endpoint", endpoint)
                .tag("status", String.valueOf(statusCode))
                .tag("application", "alphapulse-backend")
                .register(meterRegistry)
        );

        if (statusCode >= 400 || ex != null) {
            String errorType = ex != null ? ex.getClass().getSimpleName() : "HTTP_ERROR";
            Counter.builder("alphapulse.api.errors.total")
                .tag("method", method)
                .tag("endpoint", endpoint)
                .tag("status", String.valueOf(statusCode))
                .tag("error_type", errorType)
                .tag("application", "alphapulse-backend")
                .register(meterRegistry)
                .increment();

            log.warn(
                "event=metrics.request requestId={} userId={} resourceId={} result={} method={} status={} errorType={}",
                requestId(),
                userId(),
                resourceId(endpoint),
                result("failed"),
                method,
                statusCode,
                errorType
            );
        }

        if (endpoint.contains("/backtests")) {
            String metric = (statusCode >= 200 && statusCode < 300)
                ? "alphapulse.backtest.success.total"
                : "alphapulse.backtest.failures.total";

            Counter.builder(metric)
                .tag("application", "alphapulse-backend")
                .register(meterRegistry)
                .increment();
        }

        if (endpoint.contains("/prices")) {
            Counter.builder("alphapulse.price.queries.total")
                .tag("application", "alphapulse-backend")
                .register(meterRegistry)
                .increment();
        }
    }

    private String normalizeEndpoint(HttpServletRequest request) {
        String path = request.getRequestURI();
        if (path.startsWith("/api/")) {
            path = path.replaceAll("/\\d+", "/{id}")
                .replaceAll("/[a-f0-9-]{36}", "/{uuid}");
        }
        return path;
    }
}

package com.alphapulse.config;

import io.micrometer.core.instrument.Counter;
import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * Micrometer 指标配置。
 */
@Configuration
public class MetricsConfig {

    /**
     * API 请求总数。
     */
    @Bean
    public Counter apiRequestCounter(MeterRegistry registry) {
        return Counter.builder("alphapulse.api.requests.total")
            .description("Total number of API requests")
            .tag("application", "alphapulse-backend")
            .register(registry);
    }

    /**
     * API 错误总数。
     */
    @Bean
    public Counter apiErrorCounter(MeterRegistry registry) {
        return Counter.builder("alphapulse.api.errors.total")
            .description("Total number of API errors")
            .tag("application", "alphapulse-backend")
            .register(registry);
    }

    @Bean
    public Counter backtestCounter(MeterRegistry registry) {
        return Counter.builder("alphapulse.backtest.requests.total")
            .description("Total number of backtest requests")
            .tag("application", "alphapulse-backend")
            .register(registry);
    }

    @Bean
    public Counter backtestSuccessCounter(MeterRegistry registry) {
        return Counter.builder("alphapulse.backtest.success.total")
            .description("Total number of successful backtests")
            .tag("application", "alphapulse-backend")
            .register(registry);
    }

    @Bean
    public Counter backtestFailureCounter(MeterRegistry registry) {
        return Counter.builder("alphapulse.backtest.failures.total")
            .description("Total number of failed backtests")
            .tag("application", "alphapulse-backend")
            .register(registry);
    }

    @Bean
    public Counter priceQueryCounter(MeterRegistry registry) {
        return Counter.builder("alphapulse.price.queries.total")
            .description("Total number of price queries")
            .tag("application", "alphapulse-backend")
            .register(registry);
    }

    @Bean
    public Counter feignCallCounter(MeterRegistry registry) {
        return Counter.builder("alphapulse.feign.calls.total")
            .description("Total number of Feign client calls")
            .tag("application", "alphapulse-backend")
            .register(registry);
    }

    @Bean
    public Counter feignFailureCounter(MeterRegistry registry) {
        return Counter.builder("alphapulse.feign.failures.total")
            .description("Total number of Feign client failures")
            .tag("application", "alphapulse-backend")
            .register(registry);
    }

    @Bean
    public Timer apiResponseTimer(MeterRegistry registry) {
        return Timer.builder("alphapulse.api.response.time")
            .description("API response time")
            .tag("application", "alphapulse-backend")
            .register(registry);
    }

    @Bean
    public Timer backtestExecutionTimer(MeterRegistry registry) {
        return Timer.builder("alphapulse.backtest.execution.time")
            .description("Backtest execution time")
            .tag("application", "alphapulse-backend")
            .register(registry);
    }
}
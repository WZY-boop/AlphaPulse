package com.alphapulse.config;

import feign.Logger;
import feign.Request;
import feign.Retryer;
import org.springframework.cloud.client.loadbalancer.LoadBalanced;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.client.RestTemplate;

import java.util.concurrent.TimeUnit;

/**
 * Feign 配置。
 */
@Configuration
public class FeignConfig {

    /**
     * 记录完整请求/响应日志。
     */
    @Bean
    public Logger.Level feignLoggerLevel() {
        return Logger.Level.FULL;
    }

    /**
     * 关闭 Feign 自身重试，统一交给 Resilience4j 处理。
     */
    @Bean
    public Retryer feignRetryer() {
        return Retryer.NEVER_RETRY;
    }

    /**
     * Feign 超时配置。
     */
    @Bean
    public Request.Options feignRequestOptions() {
        return new Request.Options(
            5,
            TimeUnit.SECONDS,
            10,
            TimeUnit.SECONDS,
            true
        );
    }

    /**
     * 供非 Feign 的 HTTP 调用使用，启用客户端负载均衡。
     */
    @Bean
    @LoadBalanced
    public RestTemplate restTemplate() {
        return new RestTemplate();
    }
}
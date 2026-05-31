package com.alphapulse.config;

import com.alphapulse.common.interceptor.RateLimitInterceptor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.data.redis.connection.RedisConnectionFactory;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

/**
 * 限流拦截器配置。
 */
@Configuration
public class RateLimitWebConfig {

    @Bean
    public RateLimitInterceptor rateLimitInterceptor(
            @Autowired(required = false) RedisConnectionFactory redisConnectionFactory) {
        return new RateLimitInterceptor(redisConnectionFactory);
    }

    @Bean
    public WebMvcConfigurer rateLimitWebMvcConfigurer(RateLimitInterceptor rateLimitInterceptor) {
        return new WebMvcConfigurer() {
            @Override
            public void addInterceptors(InterceptorRegistry registry) {
                registry.addInterceptor(rateLimitInterceptor)
                    .addPathPatterns("/api/**")
                    .excludePathPatterns("/api/health", "/actuator/**");
            }
        };
    }
}
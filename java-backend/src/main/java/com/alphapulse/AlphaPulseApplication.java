package com.alphapulse;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.cloud.openfeign.EnableFeignClients;
import org.springframework.context.annotation.EnableAspectJAutoProxy;

/**
 * AlphaPulse 应用主类
 * 
 * @EnableFeignClients: 启用 Feign 客户端
 * @EnableAspectJAutoProxy: 启用 AOP 代理，支持 Resilience4j 注解
 */
@SpringBootApplication
@EnableFeignClients
@EnableAspectJAutoProxy
public class AlphaPulseApplication {
    public static void main(String[] args) {
        SpringApplication.run(AlphaPulseApplication.class, args);
    }
}

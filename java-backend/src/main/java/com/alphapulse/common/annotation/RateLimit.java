package com.alphapulse.common.annotation;

import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

/**
 * 接口限流注解。
 */
@Target({ElementType.METHOD, ElementType.TYPE})
@Retention(RetentionPolicy.RUNTIME)
public @interface RateLimit {

    /**
     * 令牌桶容量。
     */
    int capacity() default 10;

    /**
     * 每个时间窗口内可补充的令牌数。
     */
    int rate() default 5;

    /**
     * 时间窗口大小，单位为秒。
     */
    int timeUnit() default 1;

    /**
     * 限流维度。
     */
    KeyType keyType() default KeyType.IP;

    /**
     * 限流键类型。
     */
    enum KeyType {
        IP,
        USER,
        IP_AND_USER
    }
}
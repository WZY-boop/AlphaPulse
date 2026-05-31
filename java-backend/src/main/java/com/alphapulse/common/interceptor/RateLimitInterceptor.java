package com.alphapulse.common.interceptor;

import com.alphapulse.common.annotation.RateLimit;
import com.alphapulse.common.exception.BusinessException;
import com.alphapulse.common.exception.ErrorCode;
import com.alphapulse.common.security.SecurityUtils;
import io.github.bucket4j.Bandwidth;
import io.github.bucket4j.Bucket;
import io.github.bucket4j.BucketConfiguration;
import io.github.bucket4j.Refill;
import io.github.bucket4j.distributed.ExpirationAfterWriteStrategy;
import io.github.bucket4j.redis.lettuce.cas.LettuceBasedProxyManager;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.redis.connection.RedisConnectionFactory;
import org.springframework.data.redis.connection.lettuce.LettuceConnection;
import org.springframework.data.redis.connection.lettuce.LettuceConnectionFactory;
import org.springframework.web.method.HandlerMethod;
import org.springframework.web.servlet.HandlerInterceptor;

import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.concurrent.ConcurrentHashMap;

import static com.alphapulse.common.logging.LogFields.requestId;
import static com.alphapulse.common.logging.LogFields.resourceId;
import static com.alphapulse.common.logging.LogFields.result;
import static com.alphapulse.common.logging.LogFields.userId;

@Slf4j
public class RateLimitInterceptor implements HandlerInterceptor {

    private final LettuceBasedProxyManager<byte[]> proxyManager;

    private final ConcurrentHashMap<String, Bucket> localBuckets = new ConcurrentHashMap<>();
    private volatile boolean redisAvailable = true;

    @SuppressWarnings("unchecked")
    public RateLimitInterceptor(RedisConnectionFactory redisConnectionFactory) {
        if (redisConnectionFactory == null) {
            log.warn(
                "event=rate_limit.init requestId={} userId={} resourceId={} result={} reason=connection_factory_null",
                requestId(),
                userId(),
                resourceId("redis"),
                result("degraded")
            );
            this.proxyManager = null;
            this.redisAvailable = false;
            return;
        }

        LettuceBasedProxyManager<byte[]> manager = null;
        try {
            if (redisConnectionFactory instanceof LettuceConnectionFactory) {
                LettuceConnection connection =
                    (LettuceConnection) redisConnectionFactory.getConnection();

                if (connection == null) {
                    log.warn(
                        "event=rate_limit.init requestId={} userId={} resourceId={} result={} reason=connection_null",
                        requestId(),
                        userId(),
                        resourceId("redis"),
                        result("degraded")
                    );
                    redisAvailable = false;
                } else {
                    io.lettuce.core.api.StatefulRedisConnection<byte[], byte[]> nativeConnection =
                        (io.lettuce.core.api.StatefulRedisConnection<byte[], byte[]>) connection.getNativeConnection();

                    if (nativeConnection == null) {
                        log.warn(
                            "event=rate_limit.init requestId={} userId={} resourceId={} result={} reason=native_connection_null",
                            requestId(),
                            userId(),
                            resourceId("redis"),
                            result("degraded")
                        );
                        redisAvailable = false;
                    } else {
                        manager = LettuceBasedProxyManager.builderFor(nativeConnection)
                            .withExpirationStrategy(
                                ExpirationAfterWriteStrategy.basedOnTimeForRefillingBucketUpToMax(Duration.ofHours(24))
                            )
                            .build();
                    }
                }
            } else {
                log.warn(
                    "event=rate_limit.init requestId={} userId={} resourceId={} result={} reason=unsupported_connection_factory type={}",
                    requestId(),
                    userId(),
                    resourceId("redis"),
                    result("degraded"),
                    redisConnectionFactory.getClass().getSimpleName()
                );
                redisAvailable = false;
            }
        } catch (Exception e) {
            log.warn(
                "event=rate_limit.init requestId={} userId={} resourceId={} result={} reason=proxy_manager_init_failed message={}",
                requestId(),
                userId(),
                resourceId("redis"),
                result("degraded"),
                e.getMessage(),
                e
            );
            redisAvailable = false;
        }

        this.proxyManager = manager;
    }

    @Override
    public boolean preHandle(HttpServletRequest request, HttpServletResponse response, Object handler) {
        if (!(handler instanceof HandlerMethod handlerMethod)) {
            return true;
        }

        RateLimit rateLimit = handlerMethod.getMethodAnnotation(RateLimit.class);
        if (rateLimit == null) {
            rateLimit = handlerMethod.getBeanType().getAnnotation(RateLimit.class);
        }
        if (rateLimit == null) {
            return true;
        }

        String rateLimitKey = buildRateLimitKey(request, rateLimit);
        Bucket bucket = getBucket(rateLimitKey, rateLimit);

        if (!bucket.tryConsume(1)) {
            long retryAfter = calculateRetryAfter(bucket, rateLimit);

            log.warn(
                "event=rate_limit.enforce requestId={} userId={} resourceId={} result={} capacity={} rate={} timeUnit={} retryAfter={}",
                requestId(),
                userId(),
                resourceId(rateLimitKey),
                result("blocked"),
                rateLimit.capacity(),
                rateLimit.rate(),
                rateLimit.timeUnit(),
                retryAfter
            );

            response.setStatus(429);
            response.setHeader("Retry-After", String.valueOf(retryAfter));
            response.setContentType("application/json;charset=UTF-8");
            throw new BusinessException(ErrorCode.RATE_LIMIT_EXCEEDED);
        }

        return true;
    }

    private String buildRateLimitKey(HttpServletRequest request, RateLimit rateLimit) {
        String prefix = "rate_limit:";
        String ip = getClientIp(request);
        Long currentUserId = SecurityUtils.getCurrentUserId();

        return switch (rateLimit.keyType()) {
            case IP -> prefix + "ip:" + ip;
            case USER -> currentUserId == null ? prefix + "ip:" + ip : prefix + "user:" + currentUserId;
            case IP_AND_USER -> currentUserId == null
                ? prefix + "ip:" + ip
                : prefix + "ip:" + ip + ":user:" + currentUserId;
        };
    }

    private String getClientIp(HttpServletRequest request) {
        if (request == null) {
            return "unknown";
        }

        String ip = request.getHeader("X-Forwarded-For");
        if (ip == null || ip.isEmpty() || "unknown".equalsIgnoreCase(ip)) {
            ip = request.getHeader("X-Real-IP");
        }
        if (ip == null || ip.isEmpty() || "unknown".equalsIgnoreCase(ip)) {
            try {
                ip = request.getRemoteAddr();
            } catch (Exception e) {
                log.debug(
                    "event=rate_limit.client_ip requestId={} userId={} resourceId={} result={} reason=resolve_failed message={}",
                    requestId(),
                    userId(),
                    resourceId("client_ip"),
                    result("failed"),
                    e.getMessage()
                );
                ip = null;
            }
        }

        if (ip != null && ip.contains(",")) {
            ip = ip.split(",")[0].trim();
        }

        return ip != null ? ip : "unknown";
    }

    private Bucket getBucket(String key, RateLimit rateLimit) {
        if (redisAvailable && proxyManager != null) {
            try {
                return getBucketFromRedis(key, rateLimit);
            } catch (Exception e) {
                log.warn(
                    "event=rate_limit.redis requestId={} userId={} resourceId={} result={} reason=read_failed message={}",
                    requestId(),
                    userId(),
                    resourceId(key),
                    result("degraded"),
                    e.getMessage()
                );
                redisAvailable = false;
            }
        }

        return localBuckets.computeIfAbsent(key, k -> createBucket(rateLimit));
    }

    private Bucket getBucketFromRedis(String key, RateLimit rateLimit) {
        Bandwidth bandwidth = Bandwidth.classic(
            rateLimit.capacity(),
            Refill.intervally(rateLimit.rate(), Duration.ofSeconds(rateLimit.timeUnit()))
        );

        BucketConfiguration bucketConfiguration = BucketConfiguration.builder()
            .addLimit(bandwidth)
            .build();

        return proxyManager.builder()
            .build(key.getBytes(StandardCharsets.UTF_8), () -> bucketConfiguration);
    }

    private Bucket createBucket(RateLimit rateLimit) {
        Bandwidth bandwidth = Bandwidth.classic(
            rateLimit.capacity(),
            Refill.intervally(rateLimit.rate(), Duration.ofSeconds(rateLimit.timeUnit()))
        );

        return Bucket.builder()
            .addLimit(bandwidth)
            .build();
    }

    private long calculateRetryAfter(Bucket bucket, RateLimit rateLimit) {
        try {
            if (bucket.getAvailableTokens() > 0) {
                return 0;
            }

            double tokensPerSecond = (double) rateLimit.rate() / rateLimit.timeUnit();
            if (tokensPerSecond > 0) {
                long waitSeconds = (long) Math.ceil(1.0 / tokensPerSecond);
                return Math.min(waitSeconds, rateLimit.timeUnit());
            }
        } catch (Exception e) {
            log.debug(
                "event=rate_limit.retry_after requestId={} userId={} resourceId={} result={} reason=calculate_failed message={}",
                requestId(),
                userId(),
                resourceId("retry_after"),
                result("failed"),
                e.getMessage()
            );
        }

        return rateLimit.timeUnit();
    }
}

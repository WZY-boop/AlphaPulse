package com.alphapulse.gateway.filter;

import lombok.extern.slf4j.Slf4j;
import org.springframework.cloud.gateway.filter.GatewayFilterChain;
import org.springframework.cloud.gateway.filter.GlobalFilter;
import org.springframework.core.Ordered;
import org.springframework.core.io.buffer.DataBuffer;
import org.springframework.core.io.buffer.DataBufferUtils;
import org.springframework.http.server.reactive.ServerHttpRequest;
import org.springframework.http.server.reactive.ServerHttpRequestDecorator;
import org.springframework.http.server.reactive.ServerHttpResponse;
import org.springframework.http.server.reactive.ServerHttpResponseDecorator;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ServerWebExchange;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.Instant;

/**
 * 请求日志过滤器
 * 记录API请求和响应的详细信息
 */
@Slf4j
@Component
public class RequestLoggingFilter implements GlobalFilter, Ordered {
    
    @Override
    public Mono<Void> filter(ServerWebExchange exchange, GatewayFilterChain chain) {
        ServerHttpRequest request = exchange.getRequest();
        String path = request.getURI().getPath();
        String method = request.getMethod().name();
        String clientIp = getClientIp(request);
        Instant startTime = Instant.now();
        
        // 记录请求信息
        log.info("收到请求: method={}, path={}, ip={}, query={}", 
            method, path, clientIp, request.getURI().getQuery());
        
        // 包装响应以记录响应信息
        ServerHttpResponseDecorator responseDecorator = new ServerHttpResponseDecorator(exchange.getResponse()) {
            @Override
            public Mono<Void> writeWith(org.reactivestreams.Publisher<? extends DataBuffer> body) {
                return super.writeWith(
                    Flux.from(body)
                        .doOnNext(dataBuffer -> {
                            // 记录响应信息
                            Duration duration = Duration.between(startTime, Instant.now());
                            int statusCode = getStatusCode().value();
                            log.info("请求完成: method={}, path={}, status={}, duration={}ms, ip={}", 
                                method, path, statusCode, duration.toMillis(), clientIp);
                        })
                );
            }
        };
        
        return chain.filter(exchange.mutate().response(responseDecorator).build());
    }
    
    /**
     * 获取客户端IP
     */
    private String getClientIp(ServerHttpRequest request) {
        String xForwardedFor = request.getHeaders().getFirst("X-Forwarded-For");
        if (xForwardedFor != null && !xForwardedFor.isEmpty()) {
            return xForwardedFor.split(",")[0].trim();
        }
        String xRealIp = request.getHeaders().getFirst("X-Real-IP");
        if (xRealIp != null && !xRealIp.isEmpty()) {
            return xRealIp;
        }
        return request.getRemoteAddress() != null 
            ? request.getRemoteAddress().getAddress().getHostAddress() 
            : "unknown";
    }
    
    @Override
    public int getOrder() {
        // 优先级较低，在其他过滤器之后执行
        return Ordered.LOWEST_PRECEDENCE;
    }
}

package com.alphapulse.client;

import com.alphapulse.common.dto.PriceDataResponse;
import io.github.resilience4j.circuitbreaker.annotation.CircuitBreaker;
import io.github.resilience4j.retry.annotation.Retry;
import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestParam;

/**
 * Python量化引擎服务客户端
 * 使用Resilience4j提供重试和熔断功能
 */
@FeignClient(
    name = "quant-engine",
    // 移除url配置，使用Consul服务发现
    // url = "${quant.engine.url:http://localhost:8000}",
    fallback = QuantEngineClientFallback.class
)
public interface QuantEngineClient {
    
    /**
     * 获取股票价格数据
     * 
     * @param symbol 股票代码
     * @param start 开始日期 (YYYY-MM-DD)
     * @param end 结束日期 (YYYY-MM-DD)
     * @return 价格数据响应
     */
    /**
     * 获取股票价格数据
     * 
     * 使用Resilience4j的@CircuitBreaker和@Retry注解提供熔断和重试功能。
     * 降级处理由@FeignClient的fallback属性指定的QuantEngineClientFallback类处理。
     * 
     * @param symbol 股票代码
     * @param start 开始日期 (YYYY-MM-DD)
     * @param end 结束日期 (YYYY-MM-DD)
     * @return 价格数据响应
     */
    @GetMapping("/api/v1/prices/{symbol}")
    @CircuitBreaker(name = "quantEngine")
    @Retry(name = "quantEngine")
    PriceDataResponse getPrices(
        @PathVariable String symbol,
        @RequestParam String start,
        @RequestParam String end
    );
}

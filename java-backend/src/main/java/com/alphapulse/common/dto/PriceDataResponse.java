package com.alphapulse.common.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.LocalDate;
import java.util.List;

/**
 * 价格数据响应 DTO。
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
public class PriceDataResponse {

    @JsonProperty("symbol")
    private String symbol;

    @JsonProperty("start")
    private LocalDate start;

    @JsonProperty("end")
    private LocalDate end;

    @JsonProperty("count")
    private Integer count;

    @JsonProperty("data")
    private List<PriceData> data;
}
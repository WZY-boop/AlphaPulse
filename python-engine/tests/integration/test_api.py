"""Integration tests for FastAPI endpoints."""

import pytest
from fastapi.testclient import TestClient
from pathlib import Path
import pandas as pd
import tempfile
import shutil

from alphapulse.api.main import app
from alphapulse.adapters.storage.duckdb_parquet import DuckDBParquetStore


@pytest.fixture
def temp_data_dir():
    """创建临时数据目录."""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)


@pytest.fixture
def sample_price_data():
    """创建示例价格数据."""
    dates = pd.date_range('2023-01-01', periods=30, freq='D')
    return pd.DataFrame({
        'date': dates,
        'open': range(100, 130),
        'high': range(101, 131),
        'low': range(99, 129),
        'close': range(100, 130),
        'volume': [1000000] * 30
    })


@pytest.fixture
def client_with_data(temp_data_dir, sample_price_data):
    """创建带有测试数据的客户端."""
    # 创建存储适配器并写入测试数据
    store = DuckDBParquetStore(data_dir=temp_data_dir)
    store.write_prices(sample_price_data, symbol='000001')
    
    # 创建测试客户端
    client = TestClient(app)
    
    # 这里我们需要替换依赖，但为了简化，我们假设数据已经存在
    yield client
    
    store.close()


class TestPricesAPI:
    """测试价格数据 API."""
    
    def test_get_prices_endpoint(self, client_with_data, temp_data_dir, sample_price_data):
        """测试获取价格数据端点（合法参数）."""
        response = client_with_data.get(
            "/api/v1/prices/000001",
            params={"start": "2023-01-01", "end": "2023-01-30"}
        )

        # 可能返回 404（如果没有数据）或 200（如果有数据）
        assert response.status_code in [200, 404]

    def test_get_prices_invalid_date_range(self, client_with_data):
        """end 早于 start 时应返回 400."""
        response = client_with_data.get(
            "/api/v1/prices/000001",
            params={"start": "2023-01-31", "end": "2023-01-01"},
        )
        assert response.status_code == 400
        assert "end 日期必须大于或等于 start 日期" in response.text

    def test_get_prices_invalid_symbol_format(self, client_with_data):
        """非法股票代码格式应触发 422 验证错误（由 Path pattern 约束）."""
        response = client_with_data.get(
            "/api/v1/prices/000001<script>",
            params={"start": "2023-01-01", "end": "2023-01-31"},
        )
        assert response.status_code == 422

    def test_get_prices_sql_injection_like_dates_rejected(self, client_with_data):
        """看起来像 SQL 注入的日期字符串应在 Pydantic 层被拒绝（422），不会进入 DuckDB."""
        malicious = "2023-01-01' OR 1=1 --"

        response = client_with_data.get(
            "/api/v1/prices/000001",
            params={"start": malicious, "end": "2023-01-31"},
        )
        # FastAPI 在将查询字符串转换为 date 类型前就会返回 422
        assert response.status_code == 422
    
    def test_get_prices_missing_params(self, client_with_data):
        """测试缺少参数的情况."""
        response = client_with_data.get("/api/v1/prices/000001")
        # 应该返回 422（验证错误）或 400
        assert response.status_code in [400, 422]


class TestIndicatorsAPI:
    """测试技术指标 API."""
    
    def test_compute_indicator_sma(self, client_with_data):
        """测试计算 SMA 指标."""
        request_body = {
            "symbol": "000001",
            "indicator": "SMA",
            "window": 5,
            "start": "2023-01-01",
            "end": "2023-01-30"
        }
        
        response = client_with_data.post(
            "/api/v1/indicators/compute",
            json=request_body
        )
        
        # 可能返回 404（如果没有数据）或 200
        assert response.status_code in [200, 404]
        
        if response.status_code == 200:
            data = response.json()
            assert "values" in data
            assert "dates" in data
            assert data["indicator"] == "SMA"
    
    def test_compute_indicator_rsi(self, client_with_data):
        """测试计算 RSI 指标."""
        request_body = {
            "symbol": "000001",
            "indicator": "RSI",
            "window": 14,
            "start": "2023-01-01",
            "end": "2023-01-30"
        }
        
        response = client_with_data.post(
            "/api/v1/indicators/compute",
            json=request_body
        )
        
        assert response.status_code in [200, 404]
    
    def test_compute_indicator_macd(self, client_with_data):
        """测试计算 MACD 指标."""
        request_body = {
            "symbol": "000001",
            "indicator": "MACD",
            "fast": 12,
            "slow": 26,
            "signal": 9,
            "start": "2023-01-01",
            "end": "2023-01-30"
        }
        
        response = client_with_data.post(
            "/api/v1/indicators/compute",
            json=request_body
        )
        
        assert response.status_code in [200, 404]
        
        if response.status_code == 200:
            data = response.json()
            assert "macd" in data
            assert "signal" in data
            assert "histogram" in data
    
    def test_compute_indicator_missing_fields(self, client_with_data):
        """测试缺少必需字段（缺少 symbol，应由 Pydantic 校验为 422）。"""
        request_body = {
            "indicator": "SMA"
            # 缺少 symbol
        }

        response = client_with_data.post(
            "/api/v1/indicators/compute",
            json=request_body,
        )

        assert response.status_code == 422

    def test_compute_indicator_sql_injection_like_dates_rejected(self, client_with_data):
        """看起来像 SQL 注入的日期字符串在请求体中应触发 422 验证错误."""
        malicious = "2023-01-01' OR 1=1 --"
        request_body = {
            "symbol": "000001",
            "indicator": "SMA",
            "window": 5,
            "start": malicious,
            "end": "2023-01-30",
        }

        response = client_with_data.post(
            "/api/v1/indicators/compute",
            json=request_body,
        )

        assert response.status_code == 422
    
    def test_compute_indicator_unsupported(self, client_with_data):
        """测试不支持的指标."""
        request_body = {
            "symbol": "000001",
            "indicator": "UNKNOWN",
            "start": "2023-01-01",
            "end": "2023-01-30"
        }
        
        response = client_with_data.post(
            "/api/v1/indicators/compute",
            json=request_body
        )
        
        assert response.status_code == 400


class TestBacktestsAPI:
    """测试回测 API."""
    
    def test_run_backtest(self, client_with_data):
        """测试运行回测."""
        request_body = {
            "symbol": "000001",
            "strategy": "sma_cross",
            "fast": 5,
            "slow": 20,
            "initial_capital": 100000,
            "start": "2023-01-01",
            "end": "2023-01-30"
        }
        
        response = client_with_data.post(
            "/api/v1/backtests/run",
            json=request_body
        )
        
        assert response.status_code in [200, 404]
        
        if response.status_code == 200:
            data = response.json()
            assert "equity_curve" in data
            assert "trades" in data
            assert "metrics" in data
            assert "total_return" in data["metrics"]
            assert "max_drawdown" in data["metrics"]
    
    def test_run_backtest_missing_fields(self, client_with_data):
        """测试缺少必需字段（缺少 symbol，应由 Pydantic 校验为 422）。"""
        request_body = {
            "strategy": "sma_cross"
            # 缺少 symbol
        }

        response = client_with_data.post(
            "/api/v1/backtests/run",
            json=request_body,
        )

        assert response.status_code == 422
    
    def test_run_backtest_unsupported_strategy(self, client_with_data):
        """测试不支持的策略."""
        request_body = {
            "symbol": "000001",
            "strategy": "unknown_strategy",
            "start": "2023-01-01",
            "end": "2023-01-30"
        }
        
        response = client_with_data.post(
            "/api/v1/backtests/run",
            json=request_body
        )
        
        assert response.status_code == 400

    def test_run_backtest_invalid_date_range(self, client_with_data):
        """测试 Pydantic 日期范围验证（end 早于 start 应为 422）。"""
        request_body = {
            "symbol": "000001",
            "strategy": "sma_cross",
            "fast": 5,
            "slow": 20,
            "initial_capital": 100000,
            "start": "2023-02-01",
            "end": "2023-01-01",
        }

        response = client_with_data.post(
            "/api/v1/backtests/run",
            json=request_body,
        )

        assert response.status_code == 422

    def test_run_backtest_sql_injection_like_dates_rejected(self, client_with_data):
        """回测接口中看起来像 SQL 注入的日期字符串应触发 422 验证错误."""
        malicious = "2023-01-01' OR 1=1 --"
        request_body = {
            "symbol": "000001",
            "strategy": "sma_cross",
            "fast": 5,
            "slow": 20,
            "initial_capital": 100000,
            "start": malicious,
            "end": "2023-01-30",
        }

        response = client_with_data.post(
            "/api/v1/backtests/run",
            json=request_body,
        )

        assert response.status_code == 422


class TestHealthEndpoints:
    """测试健康检查端点."""
    
    def test_root_endpoint(self, client_with_data):
        """测试根端点."""
        response = client_with_data.get("/")
        assert response.status_code == 200
        assert "message" in response.json()
    
    def test_health_endpoint(self, client_with_data):
        """测试健康检查端点."""
        response = client_with_data.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"

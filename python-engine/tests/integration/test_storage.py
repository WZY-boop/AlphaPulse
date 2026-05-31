"""Integration tests for storage adapter."""

import pytest
import pandas as pd
import tempfile
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import date, timedelta

from alphapulse.adapters.storage.duckdb_parquet import DuckDBParquetStore


@pytest.fixture
def temp_data_dir():
    """创建临时数据目录."""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)


@pytest.fixture
def price_store(temp_data_dir):
    """创建存储适配器实例."""
    store = DuckDBParquetStore(data_dir=temp_data_dir)
    yield store
    store.close()


def test_write_and_query_prices(price_store):
    """测试写入和查询价格数据."""
    symbol = "000001"
    
    # 创建测试数据
    dates = [date.today() - timedelta(days=i) for i in range(10, 0, -1)]
    df = pd.DataFrame({
        'date': dates,
        'open': [10.0 + i * 0.1 for i in range(10)],
        'high': [10.5 + i * 0.1 for i in range(10)],
        'low': [9.5 + i * 0.1 for i in range(10)],
        'close': [10.2 + i * 0.1 for i in range(10)],
        'volume': [1000000 + i * 10000 for i in range(10)]
    })
    
    # 写入数据
    parquet_path = price_store.write_prices(df, symbol)
    assert parquet_path.exists()
    
    # 查询数据
    start_date = dates[0].strftime("%Y-%m-%d")
    end_date = dates[-1].strftime("%Y-%m-%d")
    result_df = price_store.query_prices(symbol, start_date, end_date)
    
    # 验证结果
    assert not result_df.empty
    assert len(result_df) == len(df)
    assert all(col in result_df.columns for col in ['date', 'open', 'high', 'low', 'close', 'volume'])


def test_incremental_update(price_store):
    """测试增量更新."""
    symbol = "000002"
    
    # 第一次写入
    dates1 = [date.today() - timedelta(days=i) for i in range(10, 5, -1)]
    df1 = pd.DataFrame({
        'date': dates1,
        'open': [10.0] * 5,
        'high': [10.5] * 5,
        'low': [9.5] * 5,
        'close': [10.2] * 5,
        'volume': [1000000] * 5
    })
    price_store.write_prices(df1, symbol)
    
    # 第二次写入（有重叠日期）
    dates2 = [date.today() - timedelta(days=i) for i in range(5, 0, -1)]
    df2 = pd.DataFrame({
        'date': dates2,
        'open': [11.0] * 5,
        'high': [11.5] * 5,
        'low': [10.5] * 5,
        'close': [11.2] * 5,
        'volume': [2000000] * 5
    })
    price_store.write_prices(df2, symbol)
    
    # 查询所有数据
    all_df = price_store.get_all_prices(symbol)
    
    # 应该包含所有日期，重叠日期应该使用新数据
    assert len(all_df) == 10
    # 验证重叠日期的数据是最新的
    latest_date_data = all_df[all_df['date'] == dates2[0]]
    assert len(latest_date_data) == 1
    assert latest_date_data.iloc[0]['close'] == 11.2


def test_query_prices_uses_parameter_binding_for_dates(monkeypatch, temp_data_dir):
    """验证 DuckDB 查询使用参数绑定传入 start/end，而不是字符串拼接，防止 SQL 注入."""

    class DummyResult:
        def df(self):
            # 返回空 DataFrame 即可，本测试只关心传入 SQL 与参数
            return pd.DataFrame()

    class DummyConn:
        def __init__(self):
            self.last_query = None
            self.last_params = None

        def execute(self, query, params=None):
            self.last_query = query
            self.last_params = params
            return DummyResult()

    dummy_conn = DummyConn()

    # 拦截 duckdb.connect，返回我们的 DummyConn，而不是实际连接
    monkeypatch.setattr(
        "alphapulse.adapters.storage.duckdb_parquet.duckdb.connect",
        lambda path: dummy_conn,
    )

    # 准备一个虚拟分区路径，使得 exists() 为 True，从而走到 DuckDB 查询分支
    partition_dir = temp_data_dir / "2023" / "01"
    partition_dir.mkdir(parents=True, exist_ok=True)
    dummy_parquet = partition_dir / "prices_000001.parquet"
    dummy_parquet.write_bytes(b"dummy")

    store = DuckDBParquetStore(data_dir=temp_data_dir)
    
    # 更新元数据，使查询能够找到分区
    store.partition_metadata["000001"] = ["2023/01"]
    store._save_metadata()

    malicious = "2023-01-01' OR 1=1 --"

    # 调用查询方法，内部会把 malicious 作为绑定参数传入 DummyConn.execute
    store.query_prices("000001", start=malicious, end=malicious)

    # SQL 模板中不应出现注入片段，恶意字符串只能出现在参数数组中
    assert dummy_conn.last_query is not None
    assert "OR 1=1" not in dummy_conn.last_query
    assert dummy_conn.last_params == [malicious, malicious]


def test_partitioned_storage(price_store):
    """测试分区存储功能."""
    symbol = "000003"
    
    # 创建跨月份的数据（12月底和1月初）
    dates = [
        date(2023, 12, 28),
        date(2023, 12, 29),
        date(2023, 12, 30),
        date(2024, 1, 1),
        date(2024, 1, 2),
        date(2024, 1, 3),
    ]
    df = pd.DataFrame({
        'date': dates,
        'open': [10.0] * 6,
        'high': [10.5] * 6,
        'low': [9.5] * 6,
        'close': [10.2] * 6,
        'volume': [1000000] * 6
    })
    
    # 写入数据
    price_store.write_prices(df, symbol)
    
    # 验证分区元数据
    partitions = price_store.get_partitions(symbol)
    assert "2023/12" in partitions
    assert "2024/01" in partitions
    
    # 查询跨月份数据
    result_df = price_store.query_prices(symbol, "2023-12-28", "2024-01-03")
    assert len(result_df) == 6
    
    # 查询单个月份数据
    result_df = price_store.query_prices(symbol, "2023-12-28", "2023-12-30")
    assert len(result_df) == 3
    
    # 查询另一个月份数据
    result_df = price_store.query_prices(symbol, "2024-01-01", "2024-01-03")
    assert len(result_df) == 3


def test_partition_metadata_management(price_store):
    """测试分区元数据管理."""
    symbol = "000004"
    
    # 写入不同月份的数据
    dates1 = [date(2023, 1, i) for i in range(1, 6)]
    df1 = pd.DataFrame({
        'date': dates1,
        'open': [10.0] * 5,
        'high': [10.5] * 5,
        'low': [9.5] * 5,
        'close': [10.2] * 5,
        'volume': [1000000] * 5
    })
    price_store.write_prices(df1, symbol)
    
    # 验证元数据
    partitions = price_store.get_partitions(symbol)
    assert "2023/01" in partitions
    
    # 写入另一个月份的数据
    dates2 = [date(2023, 2, i) for i in range(1, 6)]
    df2 = pd.DataFrame({
        'date': dates2,
        'open': [11.0] * 5,
        'high': [11.5] * 5,
        'low': [10.5] * 5,
        'close': [11.2] * 5,
        'volume': [2000000] * 5
    })
    price_store.write_prices(df2, symbol)
    
    # 验证元数据更新
    partitions = price_store.get_partitions(symbol)
    assert "2023/01" in partitions
    assert "2023/02" in partitions
    assert len(partitions) == 2
    
    # 验证可以列出所有股票
    symbols = price_store.list_symbols()
    assert symbol in symbols


def test_concurrent_query_prices_is_thread_safe(price_store):
    """并发查询不应共享 DuckDB 连接导致异常（每次查询使用短连接）。"""
    symbol = "000009"

    # 创建测试数据（同一分区内）
    dates = [date(2024, 1, i) for i in range(1, 21)]
    df = pd.DataFrame(
        {
            "date": dates,
            "open": [10.0] * len(dates),
            "high": [10.5] * len(dates),
            "low": [9.5] * len(dates),
            "close": [10.2] * len(dates),
            "volume": [1000000] * len(dates),
        }
    )
    price_store.write_prices(df, symbol)

    start_s = "2024-01-01"
    end_s = "2024-01-20"

    def _worker() -> int:
        result_df = price_store.query_prices(symbol, start_s, end_s)
        return len(result_df)

    # 多线程并发查询
    with ThreadPoolExecutor(max_workers=10) as pool:
        lengths = list(pool.map(lambda _: _worker(), range(30)))

    assert all(length == len(df) for length in lengths)
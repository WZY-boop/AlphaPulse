"""DuckDB + Parquet storage adapter with partitioning support."""

from pathlib import Path
from typing import Optional, List, Set
from datetime import datetime, date
import pandas as pd
import duckdb
from pyarrow import parquet
import json

from alphapulse.ports.storage import PriceStore
from alphapulse.app.settings import settings


class DuckDBParquetStore(PriceStore):
    """DuckDB + Parquet 存储实现（支持按年月分区）."""
    
    def __init__(self, data_dir: Optional[Path] = None):
        """初始化存储适配器.
        
        Args:
            data_dir: 数据目录路径，默认使用配置中的路径
        """
        try:
            self.data_dir = data_dir or settings.parquet_dir
            self.data_dir.mkdir(parents=True, exist_ok=True)
            
            # DuckDB 数据库文件路径（注意：连接不做全局单例，避免并发下共享连接导致线程安全问题）
            self.duckdb_path = settings.duckdb_path
            self.duckdb_path.parent.mkdir(parents=True, exist_ok=True)
            # 轻量触发一次创建/校验文件（短连接）
            conn = duckdb.connect(str(self.duckdb_path))
            conn.close()
            
            # 分区元数据文件路径
            self.metadata_file = self.data_dir / ".partition_metadata.json"
            self._load_metadata()
        except Exception as e:
            raise RuntimeError(f"初始化DuckDB存储适配器失败: {e}") from e

    def _open_connection(self) -> duckdb.DuckDBPyConnection:
        """为当前操作打开一个短生命周期 DuckDB 连接（并发安全）。"""
        return duckdb.connect(str(self.duckdb_path))
    
    def _load_metadata(self):
        """加载分区元数据."""
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, 'r', encoding='utf-8') as f:
                    self.partition_metadata = json.load(f)
            except (json.JSONDecodeError, IOError):
                self.partition_metadata = {}
        else:
            self.partition_metadata = {}
    
    def _save_metadata(self):
        """保存分区元数据."""
        try:
            with open(self.metadata_file, 'w', encoding='utf-8') as f:
                json.dump(self.partition_metadata, f, indent=2, ensure_ascii=False)
        except IOError:
            pass  # 如果保存失败，不影响主流程
    
    def _get_partition_path(self, symbol: str, year: int, month: int) -> Path:
        """获取分区 Parquet 文件路径.
        
        Args:
            symbol: 股票代码
            year: 年份
            month: 月份 (1-12)
            
        Returns:
            分区文件路径
        """
        partition_dir = self.data_dir / str(year) / f"{month:02d}"
        partition_dir.mkdir(parents=True, exist_ok=True)
        return partition_dir / f"prices_{symbol}.parquet"
    
    def _get_partition_key(self, symbol: str, year: int, month: int) -> str:
        """获取分区键."""
        return f"{symbol}/{year}/{month:02d}"
    
    def _get_date_partitions(self, start_date: date, end_date: date) -> List[tuple[int, int]]:
        """获取日期范围内的所有分区（年月）.
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            分区列表 [(year, month), ...]
        """
        partitions = []
        current = datetime(start_date.year, start_date.month, 1).date()
        end = datetime(end_date.year, end_date.month, 1).date()
        
        while current <= end:
            partitions.append((current.year, current.month))
            # 移动到下一个月
            if current.month == 12:
                current = datetime(current.year + 1, 1, 1).date()
            else:
                current = datetime(current.year, current.month + 1, 1).date()
        
        return partitions
    
    def _get_parquet_path(self, symbol: str) -> Path:
        """获取 Parquet 文件路径（兼容旧版本，已废弃）.
        
        注意：此方法保留用于向后兼容，新代码应使用分区存储。
        """
        return self.data_dir / f"prices_{symbol}.parquet"
    
    def write_prices(self, df: pd.DataFrame, symbol: str) -> Path:
        """写入价格数据到分区 Parquet 文件.
        
        数据按年月分区存储，每个分区一个文件。
        
        Args:
            df: 价格数据 DataFrame，必须包含 'date' 列
            symbol: 股票代码
            
        Returns:
            最后写入的文件路径
        """
        if df.empty:
            raise ValueError(f"DataFrame is empty for symbol {symbol}")
        
        if 'date' not in df.columns:
            raise ValueError("DataFrame must contain 'date' column")
        
        # 确保日期列为日期类型
        df['date'] = pd.to_datetime(df['date']).dt.date
        
        # 按年月分组写入不同分区
        df['year'] = pd.to_datetime(df['date']).dt.year
        df['month'] = pd.to_datetime(df['date']).dt.month
        
        last_path = None
        written_partitions = set()
        
        for (year, month), group_df in df.groupby(['year', 'month']):
            partition_path = self._get_partition_path(symbol, year, month)
            partition_key = self._get_partition_key(symbol, year, month)
            
            # 只保留需要的列
            group_df = group_df[['date', 'open', 'high', 'low', 'close', 'volume']].copy()
            
            # 如果分区文件已存在，读取现有数据并合并
            if partition_path.exists():
                try:
                    existing_df = pd.read_parquet(partition_path)
                    existing_df['date'] = pd.to_datetime(existing_df['date']).dt.date
                    # 合并数据，去重（保留新数据）
                    combined_df = pd.concat([existing_df, group_df], ignore_index=True)
                    combined_df = combined_df.drop_duplicates(subset=['date'], keep='last')
                    combined_df = combined_df.sort_values('date').reset_index(drop=True)
                    group_df = combined_df
                except Exception:
                    # 如果读取失败，使用新数据
                    pass
            
            # 写入分区文件
            group_df.to_parquet(partition_path, index=False, engine='pyarrow')
            
            # 更新元数据
            if symbol not in self.partition_metadata:
                self.partition_metadata[symbol] = []
            
            partition_info = f"{year}/{month:02d}"
            if partition_info not in self.partition_metadata[symbol]:
                self.partition_metadata[symbol].append(partition_info)
                self.partition_metadata[symbol].sort()
            
            written_partitions.add(partition_key)
            last_path = partition_path
        
        # 保存元数据
        self._save_metadata()
        
        # 如果没有任何写入（不应该发生），返回第一个分区路径
        if last_path is None:
            # 获取第一个日期对应的分区
            first_date = df['date'].iloc[0]
            first_year = first_date.year if isinstance(first_date, date) else pd.to_datetime(first_date).year
            first_month = first_date.month if isinstance(first_date, date) else pd.to_datetime(first_date).month
            return self._get_partition_path(symbol, first_year, first_month)
        
        return last_path
    
    def query_prices(
        self,
        symbol: str,
        start: str,
        end: str,
    ) -> pd.DataFrame:
        """使用 DuckDB 查询分区 Parquet 文件中的价格数据.
        
        只读取相关月份的分区，提升查询性能。
        
        Args:
            symbol: 股票代码
            start: 开始日期 (YYYY-MM-DD)
            end: 结束日期 (YYYY-MM-DD)
            
        Returns:
            价格数据 DataFrame
        """
        # 参数验证
        if not symbol or not symbol.strip():
            raise ValueError("股票代码不能为空")
        if not start or not start.strip():
            raise ValueError("开始日期不能为空")
        if not end or not end.strip():
            raise ValueError("结束日期不能为空")
        
        try:
            start_date = datetime.strptime(start.strip(), "%Y-%m-%d").date()
            end_date = datetime.strptime(end.strip(), "%Y-%m-%d").date()
        except ValueError as e:
            raise ValueError(f"日期格式错误，应为YYYY-MM-DD: {e}") from e
        
        if end_date < start_date:
            raise ValueError("结束日期必须晚于或等于开始日期")
        
        # 获取需要查询的分区
        partitions = self._get_date_partitions(start_date, end_date)
        
        # 收集所有相关分区文件路径
        parquet_paths = []
        for year, month in partitions:
            partition_path = self._get_partition_path(symbol.strip(), year, month)
            if partition_path.exists():
                parquet_paths.append(str(partition_path))
        
        if not parquet_paths:
            return pd.DataFrame(columns=['date', 'open', 'high', 'low', 'close', 'volume'])
        
        try:
            # 使用 DuckDB 查询多个分区文件
            # DuckDB 支持读取多个 Parquet 文件并自动合并
            conn = self._open_connection()
            try:
                if len(parquet_paths) == 1:
                    query = f"""
                    SELECT *
                    FROM read_parquet('{parquet_paths[0]}')
                    WHERE date >= ? AND date <= ?
                    ORDER BY date
                    """
                    result_df = conn.execute(query, [start, end]).df()
                else:
                    # 多个分区文件，DuckDB 支持直接读取文件列表
                    # 使用列表格式：read_parquet(['file1', 'file2', ...])
                    paths_str = ", ".join([f"'{path}'" for path in parquet_paths])
                    query = f"""
                    SELECT *
                    FROM read_parquet([{paths_str}])
                    WHERE date >= ? AND date <= ?
                    ORDER BY date
                    """
                    result_df = conn.execute(query, [start, end]).df()

                    # 去重（以防有重复数据）
                    if not result_df.empty:
                        result_df = result_df.drop_duplicates(subset=["date"], keep="first")
                        result_df = result_df.sort_values("date").reset_index(drop=True)
            finally:
                try:
                    conn.close()
                except Exception:
                    pass
            
            # 转换日期格式
            if not result_df.empty and 'date' in result_df.columns:
                result_df['date'] = pd.to_datetime(result_df['date']).dt.date
            
            return result_df
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"查询价格数据失败: symbol={symbol}, start={start}, end={end}, error={e}")
            raise RuntimeError(f"查询价格数据失败: {e}") from e
    
    def get_all_prices(self, symbol: str) -> pd.DataFrame:
        """获取所有价格数据（从所有分区）.
        
        Args:
            symbol: 股票代码
            
        Returns:
            所有价格数据 DataFrame
        """
        # 从元数据获取所有分区
        if symbol not in self.partition_metadata or not self.partition_metadata[symbol]:
            return pd.DataFrame(columns=['date', 'open', 'high', 'low', 'close', 'volume'])
        
        # 收集所有分区文件路径
        parquet_paths = []
        for partition_info in self.partition_metadata[symbol]:
            year, month = map(int, partition_info.split('/'))
            partition_path = self._get_partition_path(symbol, year, month)
            if partition_path.exists():
                parquet_paths.append(str(partition_path))
        
        if not parquet_paths:
            return pd.DataFrame(columns=['date', 'open', 'high', 'low', 'close', 'volume'])
        
        conn = self._open_connection()
        try:
            # 使用 DuckDB 读取所有分区文件
            if len(parquet_paths) == 1:
                query = f"""
                SELECT *
                FROM read_parquet('{parquet_paths[0]}')
                ORDER BY date
                """
                result_df = conn.execute(query).df()
            else:
                # 多个分区文件，DuckDB 支持直接读取文件列表
                paths_str = ", ".join([f"'{path}'" for path in parquet_paths])
                query = f"""
                SELECT *
                FROM read_parquet([{paths_str}])
                ORDER BY date
                """
                result_df = conn.execute(query).df()

                # 去重并排序
                if not result_df.empty:
                    result_df = result_df.drop_duplicates(subset=["date"], keep="first")
                    result_df = result_df.sort_values("date").reset_index(drop=True)
        finally:
            try:
                conn.close()
            except Exception:
                pass
        
        # 转换日期格式
        if not result_df.empty and 'date' in result_df.columns:
            result_df['date'] = pd.to_datetime(result_df['date']).dt.date
        
        return result_df
    
    def get_partitions(self, symbol: str) -> List[str]:
        """获取指定股票的所有分区信息.
        
        Args:
            symbol: 股票代码
            
        Returns:
            分区列表，格式为 ['YYYY/MM', ...]
        """
        return self.partition_metadata.get(symbol, [])
    
    def list_symbols(self) -> List[str]:
        """列出所有有数据的股票代码.
        
        Returns:
            股票代码列表
        """
        return list(self.partition_metadata.keys())
    
    def close(self):
        """关闭存储适配器.

        该实现采用“短连接”方式，每次查询自行创建并关闭连接，因此无需维护全局连接。
        """
        return

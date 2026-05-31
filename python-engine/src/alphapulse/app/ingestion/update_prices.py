"""Data ingestion use case: update prices."""

from datetime import datetime, date
from typing import List, Optional
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed

from alphapulse.ports.market_data import MarketDataProvider
from alphapulse.ports.storage import PriceStore


class UpdatePricesUseCase:
    """更新价格数据用例."""
    
    def __init__(
        self,
        market_data_provider: MarketDataProvider,
        price_store: PriceStore
    ):
        """初始化用例.
        
        Args:
            market_data_provider: 市场数据提供者
            price_store: 价格数据存储
        """
        self.market_data_provider = market_data_provider
        self.price_store = price_store
    
    def get_existing_dates(self, symbol: str) -> set:
        """获取已有数据的日期集合.
        
        Args:
            symbol: 股票代码
            
        Returns:
            已有日期的集合
        """
        try:
            existing_df = self.price_store.get_all_prices(symbol)
            if existing_df.empty:
                return set()
            return set(existing_df['date'].tolist())
        except Exception:
            return set()
    
    def determine_date_range(
        self,
        symbol: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> tuple[str, str]:
        """确定需要拉取数据的日期范围.
        
        Args:
            symbol: 股票代码
            start_date: 指定的开始日期
            end_date: 指定的结束日期
            
        Returns:
            (实际开始日期, 实际结束日期)
        """
        if start_date and end_date:
            return start_date, end_date
        
        # 如果没有指定日期，默认拉取最近一年的数据
        end = end_date or datetime.now().strftime('%Y-%m-%d')
        if not start_date:
            # 检查已有数据的最新日期
            existing_dates = self.get_existing_dates(symbol)
            if existing_dates:
                latest_date = max(existing_dates)
                start = latest_date.strftime('%Y-%m-%d') if isinstance(latest_date, date) else latest_date
            else:
                # 如果没有已有数据，拉取最近一年
                from datetime import timedelta
                start_dt = datetime.now() - timedelta(days=365)
                start = start_dt.strftime('%Y-%m-%d')
        else:
            start = start_date
        
        return start, end
    
    def update_single_symbol(
        self,
        symbol: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """更新单个股票的价格数据.
        
        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            更新的数据 DataFrame
        """
        # 确定日期范围
        start, end = self.determine_date_range(symbol, start_date, end_date)
        
        # 获取已有数据的日期
        existing_dates = self.get_existing_dates(symbol)
        
        # 从数据源获取数据
        df = self.market_data_provider.history_daily(symbol, start, end)
        
        if df.empty:
            return pd.DataFrame()
        
        # 过滤掉已有日期的数据（增量更新）
        if existing_dates:
            df = df[~df['date'].isin(existing_dates)]
        
        # 写入存储
        if not df.empty:
            self.price_store.write_prices(df, symbol)
        
        return df
    
    def update_multiple_symbols(
        self,
        symbols: List[str],
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        max_workers: int = 10
    ) -> dict[str, pd.DataFrame]:
        """并发更新多个股票的价格数据.
        
        Args:
            symbols: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            max_workers: 最大并发数
            
        Returns:
            每个股票代码对应的更新结果 DataFrame
        """
        results = {}
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(
                    self.update_single_symbol,
                    symbol,
                    start_date,
                    end_date
                ): symbol
                for symbol in symbols
            }
            
            for future in as_completed(futures):
                symbol = futures[future]
                try:
                    df = future.result()
                    results[symbol] = df
                except Exception as e:
                    print(f"Error updating {symbol}: {e}")
                    results[symbol] = pd.DataFrame()
        
        return results

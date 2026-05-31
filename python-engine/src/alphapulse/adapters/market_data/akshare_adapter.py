"""AkShare market data adapter."""

from typing import Optional
import pandas as pd
import akshare as ak
from tenacity import retry, stop_after_attempt, wait_exponential

from alphapulse.ports.market_data import MarketDataProvider


class AkShareAdapter(MarketDataProvider):
    """AkShare 数据源适配器."""
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def history_daily(
        self,
        symbol: str,
        start_date: str,
        end_date: str
    ) -> pd.DataFrame:
        """获取历史日线数据.
        
        Args:
            symbol: 股票代码（如 '000001'）
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)
            
        Returns:
            DataFrame with columns: date, open, high, low, close, volume
        """
        try:
            # AkShare 需要将日期格式转换为 YYYYMMDD
            start = start_date.replace("-", "")
            end = end_date.replace("-", "")
            
            # 获取股票历史数据
            df = ak.stock_zh_a_hist(
                symbol=symbol,
                period="daily",
                start_date=start,
                end_date=end,
                adjust="qfq"  # 前复权
            )
            
            if df.empty:
                return pd.DataFrame(columns=['date', 'open', 'high', 'low', 'close', 'volume'])
            
            # 标准化列名
            df = df.rename(columns={
                '日期': 'date',
                '开盘': 'open',
                '收盘': 'close',
                '最高': 'high',
                '最低': 'low',
                '成交量': 'volume'
            })
            
            # 选择需要的列
            df = df[['date', 'open', 'high', 'low', 'close', 'volume']].copy()
            
            # 转换日期格式
            df['date'] = pd.to_datetime(df['date']).dt.date
            
            # 确保数据类型正确
            numeric_cols = ['open', 'high', 'low', 'close', 'volume']
            for col in numeric_cols:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            
            # 按日期排序
            df = df.sort_values('date').reset_index(drop=True)
            
            return df
            
        except Exception as e:
            raise Exception(f"Failed to fetch data for {symbol}: {str(e)}")

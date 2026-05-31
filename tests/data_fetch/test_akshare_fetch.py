"""
AkShare 数据获取测试脚本

用于测试 AkShare 数据源的数据获取功能，验证网络连接和数据格式。

使用方法:
    python tests/data_fetch/test_akshare_fetch.py
"""

import akshare as ak
import pandas as pd


def test_fetch_stock_data():
    """测试获取股票历史数据"""
    print("正在连接 AkShare 获取数据，请稍候...")
    
    # 获取四川长虹 (600839) 的历史日线数据，使用前复权 (qfq)
    try:
        df = ak.stock_zh_a_hist(
            symbol="600839", 
            period="daily", 
            start_date="20250101", 
            end_date="20260220", 
            adjust="qfq"
        )
        
        if not df.empty:
            print("\n🎉 数据获取成功！以下是最近 5 天的行情数据：")
            # 只保留我们关心的几列并打印前5行
            print(df[['日期', '开盘', '收盘', '最高', '最低', '成交量']].tail())
        else:
            print("\n⚠️ 获取到的数据为空，请检查网络或参数。")
            
    except Exception as e:
        print(f"\n❌ 获取数据时发生错误: {e}")


if __name__ == "__main__":
    test_fetch_stock_data()

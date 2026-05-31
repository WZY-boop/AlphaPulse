"""
异步并发获取股票数据并计算持仓盈亏测试脚本

使用 asyncio 并发获取多只股票数据，并计算账户动态净值。
演示如何使用异步编程提高数据获取效率。

使用方法:
    python tests/data_fetch/test_async_fetch.py
"""

import asyncio
import time
import pytest
import akshare as ak
import pandas as pd

# 定义持仓股票池：字典格式为 {股票代码: (股票名称, 持仓数量, 成本价)}
PORTFOLIO = {
    "600839": ("四川长虹", 5000, 11.58),
    "300015": ("爱尔眼科", 3000, 13.11),
    "002651": ("利君股份", 1000, 11.90)
}


def fetch_single_stock(symbol: str) -> pd.DataFrame:
    """这是一个普通的同步函数，负责调用 AkShare 获取单只股票的最新行情"""
    try:
        df = ak.stock_zh_a_hist(
            symbol=symbol,
            period="daily",
            start_date="20260101",  # 获取今年以来的数据
            end_date="20261231",
            adjust="qfq"
        )
        return df
    except Exception as e:
        print(f"❌ 获取 {symbol} 数据失败: {e}")
        return pd.DataFrame()


@pytest.mark.asyncio
async def test_async_fetch():
    """这是我们的异步测试函数，负责并发拉取并计算盈亏"""
    print("🚀 开始并发拉取股票池数据...\n")
    start_time = time.time()
    
    # 将同步的 AkShare 拉取任务放入独立线程中并发执行
    tasks = [
        asyncio.to_thread(fetch_single_stock, symbol) 
        for symbol in PORTFOLIO.keys()
    ]
    
    # 等待所有任务同时完成
    results = await asyncio.gather(*tasks)
    
    total_cost = 0.0
    total_market_value = 0.0
    
    print("-" * 60)
    print(f"{'股票名称':<8} | {'最新收盘价':<8} | {'成本价':<6} | {'持仓量':<6} | {'浮动盈亏'}")
    print("-" * 60)
    
    # 遍历结果并计算账户动态净值
    for symbol, df in zip(PORTFOLIO.keys(), results):
        name, quantity, cost_price = PORTFOLIO[symbol]
        
        if not df.empty:
            # 获取最后一个交易日的收盘价
            latest_price = df.iloc[-1]['收盘']
            
            # 计算盈亏
            market_value = latest_price * quantity
            position_cost = cost_price * quantity
            pnl = market_value - position_cost
            
            total_cost += position_cost
            total_market_value += market_value
            
            # 格式化输出 (红色代表亏损，绿色代表盈利，终端显示时为了兼容性直接输出正负号)
            pnl_str = f"+{pnl:.2f}" if pnl > 0 else f"{pnl:.2f}"
            print(f"{name:<8} | ￥{latest_price:<8.2f} | ￥{cost_price:<5.2f} | {quantity:<6} | ￥{pnl_str}")
        else:
            print(f"{name:<8} | 获取数据失败，请检查网络")
            
    print("-" * 60)
    total_pnl = total_market_value - total_cost
    total_pnl_str = f"+{total_pnl:.2f}" if total_pnl > 0 else f"{total_pnl:.2f}"
    print(f"💰 账户总成本: ￥{total_cost:.2f}")
    print(f"📈 账户总市值: ￥{total_market_value:.2f}")
    print(f"📊 账户总盈亏: ￥{total_pnl_str}")
    
    end_time = time.time()
    print(f"\n⏱️ 并发拉取并计算完毕，总耗时: {end_time - start_time:.2f} 秒！")


if __name__ == "__main__":
    # 启动异步事件循环（直接运行脚本时）
    asyncio.run(test_async_fetch())

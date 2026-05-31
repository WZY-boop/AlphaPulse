#!/usr/bin/env python3
"""
Python 性能分析脚本
使用 cProfile 分析 Python 引擎性能

使用方法:
    python scripts/performance_profiler.py
"""

import cProfile
import pstats
import io
from pathlib import Path
import sys

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "python-engine" / "src"))

from alphapulse.app.backtest.engine import backtest_sma_cross
from alphapulse.adapters.storage.duckdb_parquet import DuckDBParquetStore
from alphapulse.domain.models import CostConfig
from datetime import date


def profile_backtest():
    """分析回测引擎性能"""
    print("=" * 60)
    print("回测引擎性能分析")
    print("=" * 60)
    
    # 创建性能分析器
    profiler = cProfile.Profile()
    
    # 初始化存储
    store = DuckDBParquetStore()
    
    # 配置成本
    cost_config = CostConfig(
        commission_rate=0.0003,
        stamp_tax=0.001,
        transfer_fee=0.00002,
        slippage=0.001
    )
    
    # 开始分析
    profiler.enable()
    
    try:
        # 执行回测
        result = backtest_sma_cross(
            store=store,
            symbol="000001",
            fast_period=5,
            slow_period=20,
            initial_capital=100000,
            start_date=date(2023, 1, 1),
            end_date=date(2023, 12, 31),
            cost_config=cost_config
        )
        
        print(f"\n回测完成:")
        print(f"  最终资金: {result.final_capital:.2f}")
        print(f"  总收益率: {result.total_return * 100:.2f}%")
        print(f"  最大回撤: {result.max_drawdown * 100:.2f}%")
        print(f"  夏普比率: {result.sharpe_ratio:.2f}")
        
    except Exception as e:
        print(f"回测失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        profiler.disable()
    
    # 分析结果
    print("\n" + "=" * 60)
    print("性能分析结果 (按累计时间排序)")
    print("=" * 60)
    
    s = io.StringIO()
    ps = pstats.Stats(profiler, stream=s)
    ps.sort_stats('cumulative')
    ps.print_stats(30)  # 显示前30个最耗时的函数
    
    print(s.getvalue())
    
    # 保存详细报告
    report_file = project_root / "docs" / "performance_profile.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        ps = pstats.Stats(profiler, stream=f)
        ps.sort_stats('cumulative')
        ps.print_stats()
    
    print(f"\n详细报告已保存到: {report_file}")
    
    # 按总时间排序
    print("\n" + "=" * 60)
    print("性能分析结果 (按总时间排序)")
    print("=" * 60)
    
    s = io.StringIO()
    ps = pstats.Stats(profiler, stream=s)
    ps.sort_stats('tottime')
    ps.print_stats(30)
    
    print(s.getvalue())


def profile_data_query():
    """分析数据查询性能"""
    print("\n" + "=" * 60)
    print("数据查询性能分析")
    print("=" * 60)
    
    profiler = cProfile.Profile()
    store = DuckDBParquetStore()
    
    profiler.enable()
    
    try:
        # 查询数据
        data = store.get_prices(
            symbol="000001",
            start_date=date(2023, 1, 1),
            end_date=date(2023, 12, 31)
        )
        
        print(f"\n查询完成:")
        print(f"  数据条数: {len(data)}")
        if len(data) > 0:
            print(f"  日期范围: {data.index[0]} 到 {data.index[-1]}")
        
    except Exception as e:
        print(f"查询失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        profiler.disable()
    
    # 分析结果
    print("\n" + "=" * 60)
    print("性能分析结果")
    print("=" * 60)
    
    s = io.StringIO()
    ps = pstats.Stats(profiler, stream=s)
    ps.sort_stats('cumulative')
    ps.print_stats(20)
    
    print(s.getvalue())


if __name__ == "__main__":
    print("开始性能分析...\n")
    
    # 分析回测性能
    profile_backtest()
    
    # 分析数据查询性能
    profile_data_query()
    
    print("\n性能分析完成!")

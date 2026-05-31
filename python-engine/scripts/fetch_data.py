#!/usr/bin/env python3
"""CLI tool for fetching stock data."""

import argparse
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from alphapulse.adapters.market_data.akshare_adapter import AkShareAdapter
from alphapulse.adapters.storage.duckdb_parquet import DuckDBParquetStore
from alphapulse.app.ingestion.update_prices import UpdatePricesUseCase


def main():
    """主函数."""
    parser = argparse.ArgumentParser(description="Fetch stock data from AkShare")
    parser.add_argument(
        "--symbol",
        type=str,
        required=True,
        help="Stock symbol (e.g., 000001)"
    )
    parser.add_argument(
        "--start",
        type=str,
        help="Start date (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--end",
        type=str,
        help="End date (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--symbols",
        type=str,
        nargs="+",
        help="Multiple stock symbols"
    )
    
    args = parser.parse_args()
    
    # 初始化适配器
    market_data_provider = AkShareAdapter()
    price_store = DuckDBParquetStore()
    use_case = UpdatePricesUseCase(market_data_provider, price_store)
    
    try:
        if args.symbols:
            # 批量更新
            print(f"Fetching data for {len(args.symbols)} symbols...")
            results = use_case.update_multiple_symbols(
                args.symbols,
                args.start,
                args.end
            )
            
            for symbol, df in results.items():
                if not df.empty:
                    print(f"✓ {symbol}: Fetched {len(df)} records")
                else:
                    print(f"✗ {symbol}: No new data")
        else:
            # 单个更新
            print(f"Fetching data for {args.symbol}...")
            df = use_case.update_single_symbol(
                args.symbol,
                args.start,
                args.end
            )
            
            if not df.empty:
                print(f"✓ Fetched {len(df)} records")
                print(f"Date range: {df['date'].min()} to {df['date'].max()}")
            else:
                print("✗ No new data")
        
        # 关闭存储连接
        price_store.close()
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

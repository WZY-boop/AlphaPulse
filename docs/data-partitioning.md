# 数据分区存储说明

## 概述

为了提高查询性能，AlphaPulse 系统实现了按年月分区的 Parquet 数据存储。数据不再存储在单个文件中，而是按年月分区存储，每个分区一个文件。

## 存储结构

### 目录结构

```
data/parquet/
├── .partition_metadata.json    # 分区元数据文件
├── 2023/
│   ├── 01/
│   │   ├── prices_000001.parquet
│   │   ├── prices_000002.parquet
│   │   └── ...
│   ├── 02/
│   │   └── ...
│   └── ...
├── 2024/
│   ├── 01/
│   │   └── ...
│   └── ...
└── ...
```

### 分区规则

- **分区粒度**: 按年月分区（YYYY/MM）
- **文件命名**: `prices_{symbol}.parquet`
- **完整路径**: `data/parquet/YYYY/MM/prices_{symbol}.parquet`

## 功能特性

### 1. 自动分区

写入数据时，系统会自动根据数据的日期将数据分组到对应的年月分区中：

```python
from alphapulse.adapters.storage.duckdb_parquet import DuckDBParquetStore

store = DuckDBParquetStore()

# 写入跨月份的数据
df = pd.DataFrame({
    'date': ['2023-12-28', '2023-12-29', '2024-01-01', '2024-01-02'],
    'open': [10.0, 10.1, 10.2, 10.3],
    # ... 其他列
})

store.write_prices(df, '000001')
# 数据会自动写入到 2023/12 和 2024/01 两个分区
```

### 2. 分区感知查询

查询时，系统只读取相关月份的分区文件，大幅提升查询性能：

```python
# 查询跨月份数据
result = store.query_prices('000001', '2023-12-28', '2024-01-02')
# 只读取 2023/12 和 2024/01 两个分区，而不是所有数据

# 查询单个月份数据
result = store.query_prices('000001', '2024-01-01', '2024-01-31')
# 只读取 2024/01 分区
```

### 3. 分区元数据管理

系统维护一个分区元数据文件（`.partition_metadata.json`），记录每个股票有哪些分区：

```json
{
  "000001": ["2023/01", "2023/02", "2023/03", "2024/01"],
  "000002": ["2023/12", "2024/01"]
}
```

### 4. 增量更新

支持增量更新，新数据会自动合并到对应分区：

```python
# 第一次写入
store.write_prices(df1, '000001')  # 写入 2024/01 分区

# 第二次写入（有重叠日期）
store.write_prices(df2, '000001')  # 自动合并到 2024/01 分区，去重保留新数据
```

## API 方法

### `write_prices(df, symbol)`

写入价格数据到分区 Parquet 文件。

- **参数**:
  - `df`: 价格数据 DataFrame，必须包含 'date' 列
  - `symbol`: 股票代码
- **返回**: 最后写入的文件路径

### `query_prices(symbol, start, end)`

查询指定日期范围内的价格数据。

- **参数**:
  - `symbol`: 股票代码
  - `start`: 开始日期 (YYYY-MM-DD)
  - `end`: 结束日期 (YYYY-MM-DD)
- **返回**: 价格数据 DataFrame

### `get_all_prices(symbol)`

获取所有价格数据（从所有分区）。

- **参数**:
  - `symbol`: 股票代码
- **返回**: 所有价格数据 DataFrame

### `get_partitions(symbol)`

获取指定股票的所有分区信息。

- **参数**:
  - `symbol`: 股票代码
- **返回**: 分区列表，格式为 `['YYYY/MM', ...]`

### `list_symbols()`

列出所有有数据的股票代码。

- **返回**: 股票代码列表

## 性能优势

### 查询性能提升

1. **分区剪枝**: 只读取相关月份的分区，减少 I/O 操作
2. **并行读取**: DuckDB 支持并行读取多个分区文件
3. **索引优化**: 每个分区文件较小，查询更快

### 存储优化

1. **文件大小**: 每个分区文件较小，便于管理和备份
2. **增量更新**: 只需更新相关分区，不影响其他分区
3. **数据清理**: 可以按分区删除过期数据

## 迁移说明

### 从旧版本迁移

如果系统中已有旧格式的数据（单个文件存储），可以：

1. **保持兼容**: 系统会继续支持查询旧格式数据
2. **逐步迁移**: 新写入的数据自动使用分区存储
3. **手动迁移**: 可以编写脚本将旧数据迁移到新格式

### 数据迁移脚本示例

```python
from alphapulse.adapters.storage.duckdb_parquet import DuckDBParquetStore
import pandas as pd
from pathlib import Path

store = DuckDBParquetStore()
old_data_dir = Path("./data/parquet")

# 遍历旧文件
for old_file in old_data_dir.glob("prices_*.parquet"):
    symbol = old_file.stem.replace("prices_", "")
    
    # 读取旧数据
    df = pd.read_parquet(old_file)
    
    # 写入新分区存储
    store.write_prices(df, symbol)
    
    # 可选：删除旧文件
    # old_file.unlink()
```

## 注意事项

1. **元数据文件**: `.partition_metadata.json` 文件用于快速查找分区，不要手动修改
2. **日期格式**: 确保 DataFrame 中的 'date' 列是日期类型
3. **分区粒度**: 当前按年月分区，如需更细粒度（如按日），可以修改 `_get_partition_path` 方法
4. **数据一致性**: 写入时会自动去重（保留新数据），确保数据一致性

## 未来改进

1. **分区压缩**: 定期压缩旧分区，减少存储空间
2. **分区合并**: 自动合并小分区，优化查询性能
3. **分区统计**: 记录每个分区的数据量、大小等统计信息
4. **自动清理**: 自动删除超过保留期的分区数据

# 数据获取测试脚本

本目录包含用于测试各种数据源连接和数据获取功能的测试脚本。

## 目录结构

```
tests/data_fetch/
├── __init__.py              # Python 包初始化文件
├── README.md                # 本说明文档
└── test_akshare_fetch.py    # AkShare 数据获取测试脚本
```

## 测试脚本说明

### test_akshare_fetch.py

测试 AkShare 数据源的数据获取功能，验证：
- 网络连接是否正常
- 数据格式是否正确
- 数据内容是否完整

**测试股票**: 四川长虹 (600839)  
**数据范围**: 2025-01-01 至 2026-02-20  
**复权方式**: 前复权 (qfq)

## 使用方法

### 前置要求

确保已安装必要的依赖：

```bash
# 如果使用 Poetry（推荐）
cd python-engine
poetry install

# 或者使用 pip
pip install akshare pandas
```

### 运行测试

```bash
# 方式一：直接运行（从项目根目录）
python tests/data_fetch/test_akshare_fetch.py

# 方式二：使用 Poetry（从 python-engine 目录）
cd python-engine
poetry run python ../tests/data_fetch/test_akshare_fetch.py

# 方式三：使用 pytest（从项目根目录）
pytest tests/data_fetch/test_akshare_fetch.py -v
```

## 预期输出

成功时输出示例：

```
正在连接 AkShare 获取数据，请稍候...

🎉 数据获取成功！以下是最近 5 天的行情数据：
           日期     开盘     收盘     最高     最低        成交量
...
```

## 故障排查

### 网络连接问题

如果遇到网络连接错误：
1. 检查网络连接是否正常
2. 确认可以访问 AkShare 数据源
3. 检查防火墙设置

### 依赖问题

如果提示缺少模块：
```bash
pip install akshare pandas
```

### 数据为空

如果获取的数据为空：
1. 检查股票代码是否正确
2. 检查日期范围是否有效
3. 确认该股票在指定日期范围内有交易数据

## 扩展测试

可以修改 `test_akshare_fetch.py` 中的参数来测试其他股票：

```python
# 修改股票代码
symbol = "000001"  # 平安银行

# 修改日期范围
start_date = "20240101"
end_date = "20241231"

# 修改复权方式
adjust = "hfq"  # 后复权
# 或
adjust = ""     # 不复权
```

## 相关文档

- [AkShare 官方文档](https://akshare.readthedocs.io/)
- [项目测试指南](../docs/TESTING-GUIDE.md)

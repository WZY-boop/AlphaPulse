# 性能测试使用指南

本文档说明如何使用性能测试和优化工具。

## 📋 目录

- [压力测试](#压力测试)
- [性能分析](#性能分析)
- [数据库优化](#数据库优化)
- [缓存使用](#缓存使用)

---

## 压力测试

### 安装依赖

```bash
pip install locust
```

### 运行压力测试

#### 方式一：Web UI（推荐）

```bash
locust -f scripts/load_test.py --host=http://localhost:8081
```

然后访问 http://localhost:8089 启动测试。

#### 方式二：命令行模式

```bash
# 100个用户，每秒增加10个用户，运行60秒
locust -f scripts/load_test.py --host=http://localhost:8081 --headless -u 100 -r 10 -t 60s

# 更多选项
locust -f scripts/load_test.py \
  --host=http://localhost:8081 \
  --headless \
  -u 100 \          # 并发用户数
  -r 10 \           # 用户增长速率（每秒）
  -t 60s \          # 测试时长
  --html=report.html  # 生成HTML报告
```

### 测试场景

压力测试脚本会模拟以下场景：

1. **价格数据查询** (权重: 3) - 高频操作
2. **技术指标计算** (权重: 2) - 中频操作
3. **回测执行** (权重: 1) - 低频但耗时操作
4. **用户信息查询** (权重: 2) - 需要认证
5. **策略列表查询** (权重: 1) - 需要认证

### 查看结果

测试完成后，可以在Web UI查看：
- 总请求数和失败数
- 响应时间统计（平均、中位数、95%、99%）
- 各接口性能指标
- 实时图表

---

## 性能分析

### 运行性能分析

```bash
cd python-engine
python ../scripts/performance_profiler.py
```

### 分析内容

脚本会分析：
1. **回测引擎性能** - 识别最耗时的函数
2. **数据查询性能** - 分析查询耗时

### 查看报告

详细报告保存在 `docs/performance_profile.txt`，包含：
- 函数调用次数
- 累计时间
- 平均时间
- 调用关系

---

## 数据库优化

### 执行索引优化

```bash
mysql -u root -p alphapulse < scripts/optimize_database_indexes.sql
```

### 优化内容

脚本会添加以下索引：
- `idx_users_created_at` - 用户创建时间索引
- `idx_accounts_balance` - 账户余额索引
- `idx_accounts_created_at` - 账户创建时间索引
- `idx_strategies_user_created` - 策略用户+创建时间复合索引
- `idx_strategies_created_at` - 策略创建时间索引

### 查看索引使用情况

```sql
-- 查看表的所有索引
SELECT 
    TABLE_NAME,
    INDEX_NAME,
    COLUMN_NAME,
    SEQ_IN_INDEX,
    CARDINALITY
FROM 
    INFORMATION_SCHEMA.STATISTICS
WHERE 
    TABLE_SCHEMA = 'alphapulse'
ORDER BY 
    TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX;
```

---

## 缓存使用

### Redis缓存配置

缓存已自动应用于以下接口：
- **价格数据查询** (`/api/v1/prices/{symbol}`) - 缓存30分钟
- **技术指标计算** (`/api/v1/indicators/compute`) - 缓存1小时

### 查看缓存统计

可以通过Python代码查看缓存统计：

```python
from alphapulse.common.cache import get_cache_stats

stats = get_cache_stats()
print(stats)
```

### 清除缓存

```python
from alphapulse.common.cache import invalidate_cache

# 清除所有价格缓存
invalidate_cache("prices")

# 清除所有指标缓存
invalidate_cache("indicators")
```

### 缓存键格式

缓存键格式：`cache:{prefix}:{hash}`

例如：
- `cache:prices:a1b2c3d4` - 价格数据缓存
- `cache:indicators:e5f6g7h8` - 指标计算结果缓存

---

## 性能优化建议

### 1. 短期优化（已完成）

- ✅ Redis缓存热点数据
- ✅ 数据库索引优化
- ✅ 连接池配置

### 2. 中期优化（建议）

1. **回测引擎优化**
   - 使用多进程/多线程
   - 优化数据加载
   - 使用更高效的算法

2. **API优化**
   - 添加响应压缩
   - 实现分页查询
   - 优化序列化性能

3. **缓存策略优化**
   - 实现缓存预热
   - 优化缓存键设计
   - 实现缓存失效策略

### 3. 长期优化（规划）

1. **架构优化**
   - 引入消息队列
   - 实现读写分离
   - 使用CDN加速

2. **监控和告警**
   - 完善性能监控
   - 设置性能告警
   - 定期性能测试

---

## 相关文档

- [性能测试报告](docs/performance-test-report.md)
- [架构设计文档](docs/architecture.md)
- [TODO优先级计划](docs/TODO-PRIORITY-PLAN.md)

---

**最后更新**: 2025年1月

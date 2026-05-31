# 压力测试完整指南

本文档提供详细的压力测试运行步骤，帮助您获取实际性能数据。

## 📋 目录

- [前置准备](#前置准备)
- [快速开始](#快速开始)
- [详细步骤](#详细步骤)
- [结果分析](#结果分析)
- [常见问题](#常见问题)

---

## 前置准备

### 1. 确保服务运行

压力测试需要以下服务正常运行：

```bash
# 检查服务状态
curl http://localhost:8081/health          # API Gateway
curl http://localhost:8000/health           # Python Engine
curl http://localhost:8080/actuator/health  # Java Backend
```

### 2. 安装依赖

```bash
# 安装 Locust
pip install locust

# 或使用 pip3
pip3 install locust
```

### 3. 准备测试数据

确保数据库中有测试数据：
- 至少 5 个测试用户（testuser1 到 testuser10）
- 股票价格数据（000001, 000002, 600000 等）

---

## 快速开始

### Windows 用户

```bash
# 运行快速启动脚本
scripts\run_load_test.bat
```

### Linux/Mac 用户

```bash
# 添加执行权限
chmod +x scripts/run_load_test.sh

# 运行脚本
bash scripts/run_load_test.sh
```

---

## 详细步骤

### 方式一：Web UI 模式（推荐）

#### 步骤 1: 启动 Locust

```bash
locust -f scripts/load_test.py --host=http://localhost:8081
```

#### 步骤 2: 打开 Web UI

在浏览器中访问：http://localhost:8089

#### 步骤 3: 配置测试参数

在 Web UI 中设置：
- **Number of users**: 并发用户数（建议从 10 开始）
- **Spawn rate**: 用户增长速率（建议 2-5 用户/秒）
- **Host**: http://localhost:8081（已自动填充）

#### 步骤 4: 启动测试

点击 "Start swarming" 按钮开始测试。

#### 步骤 5: 查看实时结果

Web UI 会实时显示：
- **Statistics**: 各接口的请求统计
- **Charts**: 响应时间和 RPS 图表
- **Failures**: 失败的请求详情
- **Exceptions**: 异常信息

#### 步骤 6: 停止测试

点击 "Stop" 按钮停止测试，或点击 "Download Report" 下载报告。

---

### 方式二：命令行模式

#### 快速测试（30秒）

```bash
locust -f scripts/load_test.py \
  --host=http://localhost:8081 \
  --headless \
  -u 50 \
  -r 5 \
  -t 30s \
  --html=load_test_report.html
```

#### 中等压力测试（2分钟）

```bash
locust -f scripts/load_test.py \
  --host=http://localhost:8081 \
  --headless \
  -u 100 \
  -r 10 \
  -t 120s \
  --html=load_test_report.html
```

#### 高压力测试（5分钟）

```bash
locust -f scripts/load_test.py \
  --host=http://localhost:8081 \
  --headless \
  -u 200 \
  -r 20 \
  -t 300s \
  --html=load_test_report.html
```

#### 参数说明

- `-f scripts/load_test.py`: 测试脚本路径
- `--host=http://localhost:8081`: API Gateway 地址
- `--headless`: 无头模式（不启动 Web UI）
- `-u 100`: 并发用户数
- `-r 10`: 用户增长速率（每秒增加的用户数）
- `-t 120s`: 测试时长（120秒）
- `--html=report.html`: 生成 HTML 报告

---

## 结果分析

### 关键指标说明

#### 1. 响应时间指标

- **Average (平均)**: 所有请求的平均响应时间
- **Median (中位数)**: 50% 的请求响应时间低于此值
- **95%**: 95% 的请求响应时间低于此值
- **99%**: 99% 的请求响应时间低于此值
- **Max (最大)**: 最慢的请求响应时间

**性能标准**:
- 平均响应时间 < 200ms: 优秀
- 平均响应时间 < 500ms: 良好
- 平均响应时间 < 1000ms: 可接受
- 平均响应时间 > 1000ms: 需要优化

#### 2. 吞吐量指标

- **RPS (Requests Per Second)**: 每秒请求数
- **Total Requests**: 总请求数
- **Total Failures**: 总失败数
- **Fail Ratio**: 失败率

**性能标准**:
- 失败率 < 0.1%: 优秀
- 失败率 < 1%: 良好
- 失败率 < 5%: 可接受
- 失败率 > 5%: 需要优化

#### 3. 各接口性能

查看各接口的独立性能指标：
- `/api/v1/prices` - 价格查询（高频）
- `/api/v1/indicators/{indicator}` - 指标计算（中频）
- `/api/v1/backtests/run` - 回测执行（低频但耗时）
- `/api/users/me` - 用户信息（需要认证）
- `/api/strategies` - 策略列表（需要认证）

---

### 示例结果分析

#### 示例 1: 轻量级测试（50用户，30秒）

```
关键指标:
  总请求数: 1,234
  总失败数: 2
  失败率: 0.16%
  平均响应时间: 145.23ms
  95% 响应时间: 320.45ms
  99% 响应时间: 512.67ms
  RPS: 41.13
```

**分析**:
- ✅ 失败率很低（0.16%），系统稳定
- ✅ 平均响应时间良好（145ms）
- ✅ RPS 达到 41，性能不错

#### 示例 2: 中等压力测试（100用户，2分钟）

```
关键指标:
  总请求数: 8,456
  总失败数: 45
  失败率: 0.53%
  平均响应时间: 234.56ms
  95% 响应时间: 567.89ms
  99% 响应时间: 1234.56ms
  RPS: 70.47
```

**分析**:
- ⚠️ 失败率略有上升（0.53%），但仍可接受
- ⚠️ 平均响应时间增加（234ms），可能接近瓶颈
- ✅ RPS 提升到 70，吞吐量增加

#### 示例 3: 高压力测试（200用户，5分钟）

```
关键指标:
  总请求数: 45,678
  总失败数: 1,234
  失败率: 2.70%
  平均响应时间: 456.78ms
  95% 响应时间: 1234.56ms
  99% 响应时间: 2345.67ms
  RPS: 152.26
```

**分析**:
- ⚠️ 失败率明显上升（2.70%），需要关注
- ⚠️ 平均响应时间增加（456ms），性能下降
- ⚠️ 99% 响应时间超过 2 秒，用户体验受影响
- ✅ RPS 达到 152，但稳定性下降

---

## 常见问题

### Q1: 连接被拒绝

**错误**: `Connection refused`

**原因**: API 服务未启动或端口不正确

**解决**:
1. 检查 API Gateway 是否运行在 8081 端口
2. 检查防火墙设置
3. 确认服务健康状态：`curl http://localhost:8081/health`

---

### Q2: 大量认证失败

**错误**: 登录失败或 Token 无效

**原因**: 测试用户不存在或密码错误

**解决**:
1. 确保数据库中有测试用户（testuser1 到 testuser10）
2. 检查用户密码是否为 `Test123456!`
3. 查看 API 日志确认具体错误

---

### Q3: 响应时间过长

**现象**: 平均响应时间 > 1000ms

**可能原因**:
1. 数据库查询慢
2. 缓存未生效
3. 服务资源不足

**解决**:
1. 检查数据库索引是否优化
2. 确认 Redis 缓存是否工作
3. 查看服务器 CPU/内存使用率
4. 运行性能分析工具定位瓶颈

---

### Q4: 失败率过高

**现象**: 失败率 > 5%

**可能原因**:
1. 服务过载
2. 数据库连接池耗尽
3. 限流触发

**解决**:
1. 降低并发用户数
2. 检查数据库连接池配置
3. 查看限流配置是否过严
4. 检查服务日志

---

### Q5: Locust 安装失败

**错误**: `pip install locust` 失败

**解决**:
```bash
# 使用国内镜像
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple locust

# 或升级 pip
python -m pip install --upgrade pip
pip install locust
```

---

## 性能优化建议

### 根据测试结果优化

1. **如果响应时间过长**:
   - 检查数据库查询性能
   - 优化慢查询
   - 增加缓存命中率

2. **如果失败率过高**:
   - 增加服务实例
   - 优化数据库连接池
   - 调整限流策略

3. **如果 RPS 不达标**:
   - 优化代码性能
   - 使用异步处理
   - 增加服务器资源

---

## 下一步

完成压力测试后，建议：

1. **记录测试结果**: 保存 HTML 报告和关键指标
2. **分析性能瓶颈**: 使用性能分析工具定位问题
3. **优化系统**: 根据测试结果进行针对性优化
4. **定期测试**: 建立定期压力测试机制

---

## 相关文档

- [性能测试使用指南](../scripts/PERFORMANCE_TESTING.md)
- [性能测试报告模板](performance-test-report.md)
- [性能优化建议](../docs/TODO-PRIORITY-PLAN.md)

---

**最后更新**: 2025年1月

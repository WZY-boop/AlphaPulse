# 架构设计文档

## 系统架构概述

AlphaPulse 采用**微服务架构**和**分层/六边形架构（Ports & Adapters）**设计，确保核心业务逻辑与外部依赖完全解耦，实现高可扩展性和可维护性。

### 架构分层

```
┌─────────────────────────────────────────────────────────────┐
│                     前端展示层 (Presentation Layer)          │
│                    Vue.js + ECharts 可视化                    │
└───────────────────────┬─────────────────────────────────────┘
                        │ HTTP/REST API
┌───────────────────────┴─────────────────────────────────────┐
│                   业务中台层 (Business Layer)                 │
│          Java + Spring Boot (用户、账户、策略管理)            │
└───────────────────────┬─────────────────────────────────────┘
                        │ REST API
┌───────────────────────┴─────────────────────────────────────┐
│                   量化引擎层 (Quant Engine Layer)             │
│         Python + FastAPI (指标计算、回测、数据分析)          │
└───────────────────────┬─────────────────────────────────────┘
                        │
┌───────────────────────┴─────────────────────────────────────┐
│                   数据接入层 (Data Ingestion Layer)           │
│              Python + asyncio (AkShare 数据采集)             │
└───────────────────────┬─────────────────────────────────────┘
                        │
┌───────────────────────┴─────────────────────────────────────┐
│                   数据存储层 (Storage Layer)                  │
│  Parquet (冷数据) + DuckDB (分析) + MySQL (业务) + Redis (缓存) │
└─────────────────────────────────────────────────────────────┘
```

## 核心设计原则

### 1. 领域驱动设计（DDD）

Python 引擎层采用 **Ports & Adapters（六边形架构）**：

- **Domain Layer（领域层）**: 纯业务逻辑，无外部依赖
  - `domain/models.py`: 数据模型
  - `domain/indicators.py`: 技术指标计算
  - `domain/portfolio/`: 回测结果模型

- **Ports Layer（端口层）**: 抽象接口
  - `ports/market_data.py`: 市场数据提供者接口
  - `ports/storage.py`: 存储接口

- **Adapters Layer（适配器层）**: 具体实现
  - `adapters/market_data/akshare_adapter.py`: AkShare 数据源
  - `adapters/storage/duckdb_parquet.py`: DuckDB + Parquet 存储

- **App Layer（应用层）**: 用例编排
  - `app/ingestion/`: 数据采集用例
  - `app/analytics/`: 分析用例
  - `app/backtest/`: 回测用例

### 2. 微服务通信

- **Java 业务中台 ↔ Python 量化引擎**: REST API (Feign Client)
- **前端 ↔ Java 后端**: REST API
- **前端 ↔ Python 引擎**: REST API (通过 Nginx 代理)

### 3. 数据分层存储

- **Parquet**: 历史 K 线数据（列式存储，压缩率高）
- **DuckDB**: 分析型数据库（查询 Parquet 文件，极速分析）
- **MySQL**: 业务数据（用户、账户、策略配置）
- **Redis**: 缓存热点数据、限流计数

### 4. 前后端分离

- Vue.js 前端通过 REST API 与后端交互
- 使用 JWT Token 进行身份认证
- Nginx 反向代理统一 API 入口

## 技术选型理由

### Python 量化引擎

**选型**: FastAPI + Pandas + NumPy + DuckDB

**理由**:
- **FastAPI**: 高性能异步框架，自动生成 API 文档
- **Pandas**: 金融数据处理标准库
- **DuckDB**: 列式分析数据库，查询 Parquet 文件性能极佳
- **AkShare**: 免费 A 股数据源

### Java 业务中台

**选型**: Spring Boot 3.x + Spring Data JPA + MySQL

**理由**:
- **Spring Boot**: 企业级 Java 框架，生态成熟
- **Spring Data JPA**: ORM 框架，简化数据库操作
- **MySQL**: 关系型数据库，适合业务数据存储
- **Feign Client**: 简化微服务间调用

### Vue.js 前端

**选型**: Vue 3 + Vite + ECharts + Element Plus

**理由**:
- **Vue 3**: 渐进式框架，学习曲线平缓
- **Vite**: 极速构建工具
- **ECharts**: 专业金融图表库
- **Element Plus**: 企业级 UI 组件库

### 数据存储

**Parquet + DuckDB**:
- Parquet 列式存储，压缩率高（单只股票 1 年数据约 100-200KB）
- DuckDB 直接查询 Parquet，无需导入，查询速度 < 100ms
- 适合时间序列数据分析场景

**MySQL**:
- 关系型数据库，适合业务数据（用户、账户、策略）
- ACID 特性保证数据一致性
- 支持事务和复杂查询

**Redis**:
- 内存数据库，适合缓存和限流
- 支持多种数据结构（String, Hash, Set 等）

## 安全设计

### 1. 身份认证

- **JWT Token**: 无状态认证，支持分布式部署
- **Token 过期**: 24 小时自动过期
- **密码加密**: BCrypt 哈希加密

### 2. API 限流

- **登录/注册**: 5次/分钟（基于IP，防止暴力破解）
- **回测接口**: 10次/小时（防止资源滥用）
- **价格查询**: 100次/分钟
- **策略查询**: 30次/分钟（基于用户ID）

### 3. 输入验证

- **Java**: Bean Validation (`@Valid`, `@NotNull`, `@Email` 等)
- **Python**: Pydantic 模型验证
- **XSS 防护**: 文本字段字符白名单校验
- **SQL 注入防护**: JPA 参数化查询，DuckDB 参数绑定

### 4. 错误处理

- 统一错误响应格式
- 敏感信息脱敏（密码、Token）
- 详细日志记录（JSON 格式，包含请求ID）

## 性能优化

### 1. 数据采集

- **并发采集**: 使用 `asyncio` 和 `aiohttp`，支持批量股票并发拉取
- **增量更新**: 只拉取缺失日期的数据
- **重试机制**: 使用 `tenacity` 库，指数退避重试

### 2. 数据查询

- **DuckDB**: 列式存储 + 向量化执行，查询性能 < 100ms
- **Redis 缓存**: 缓存热点数据，减少数据库查询
- **索引优化**: MySQL 表添加必要索引

### 3. API 性能

- **异步处理**: FastAPI 异步框架，支持高并发
- **连接池**: MySQL 和 Redis 连接池配置
- **响应压缩**: Nginx Gzip 压缩

## 部署架构

### Docker Compose 部署

```
┌─────────────┐
│   Nginx     │ (Vue Frontend)
│  Port: 5173 │
└──────┬──────┘
       │
       ├─────────────────┐
       │                 │
┌──────▼──────┐  ┌──────▼──────┐
│Java Backend │  │Python Engine│
│ Port: 8080  │  │ Port: 8000  │
└──────┬──────┘  └──────┬──────┘
       │                 │
       ├────────┬────────┘
       │        │
┌──────▼──────┐ ┌──────▼──────┐
│   MySQL     │ │   Redis     │
│ Port: 3306  │ │ Port: 6379  │
└─────────────┘ └─────────────┘
```

### 服务依赖关系

- **Vue Frontend** → Java Backend, Python Engine
- **Java Backend** → MySQL, Redis, Python Engine
- **Python Engine** → Redis, Parquet/DuckDB

### 数据持久化

- **MySQL**: `mysql_data` volume
- **Redis**: `redis_data` volume
- **Python Data**: `python_data` volume (Parquet + DuckDB)

## 扩展性设计

### 水平扩展

- **无状态服务**: Java 后端和 Python 引擎可水平扩展
- **负载均衡**: 使用 Nginx 或云负载均衡器
- **数据库**: MySQL 主从复制，Redis 哨兵模式

### 垂直扩展

- **缓存优化**: 增加 Redis 内存
- **数据库优化**: MySQL 读写分离，添加索引
- **计算优化**: Python 引擎使用多进程/多线程

## 监控和日志

### 日志

- **格式**: JSON 格式，便于日志聚合
- **级别**: DEBUG, INFO, WARN, ERROR
- **追踪**: 请求ID 追踪，支持分布式追踪

### 健康检查

- **Docker Healthcheck**: 所有服务配置健康检查
- **Actuator**: Java 后端提供 `/actuator/health` 端点
- **FastAPI**: Python 引擎提供 `/health` 端点

## 未来优化方向

### 短期（Phase 7+）

- WebSocket 实时行情推送
- 更多技术指标（布林带、KDJ、CCI）
- 多股票组合回测

### 中期（Phase 8+）

- 服务注册中心（Consul/Eureka）
- 分布式追踪（Jaeger）
- 策略参数优化（网格搜索、遗传算法）
- 定时任务调度（Celery + Redis）

### 长期（Phase 9+）

- 机器学习因子挖掘
- 实时交易接口（模拟交易）
- 多因子模型和组合优化
- 分布式回测（Ray/Dask）

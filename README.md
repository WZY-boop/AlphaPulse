# AlphaPulse - 基于微服务架构的分布式股票量化分析系统

## 项目简介

AlphaPulse 是一个基于微服务架构的分布式股票量化分析与投研平台，专注于 A 股市场的数据获取、技术指标计算、策略回测与可视化展示。本项目旨在展示系统架构设计、数据工程和前后端分离开发能力的企业级实战项目。

## 技术栈

### 后端技术栈
- **Python 量化引擎层**：Python 3.11+, FastAPI, Pandas, NumPy, AkShare, DuckDB, PyArrow
- **Java 业务中台层**：Java 17+, Spring Boot, Spring Data JPA, MySQL, Redis, Feign Client
- **数据存储**：Parquet (列式存储), DuckDB (分析型数据库), MySQL (业务数据), Redis (缓存)

### 前端技术栈
- **Vue.js 3** + **Vite** + **ECharts** + **Element Plus**

### 工程化工具
- **容器化**：Docker, Docker Compose
- **CI/CD**：GitHub Actions
- **代码质量**：Ruff, Black, MyPy (Python), Pre-commit hooks

## 系统架构

```mermaid
graph TB
    subgraph "前端展示层"
        A[Vue.js + ECharts]
    end
    
    subgraph "业务中台层"
        B[Java + Spring Boot]
    end
    
    subgraph "量化引擎层"
        C[Python + FastAPI]
    end
    
    subgraph "数据接入层"
        D[AkShare 数据采集]
    end
    
    subgraph "数据存储层"
        E[Parquet + DuckDB]
        F[MySQL]
        G[Redis]
    end
    
    A -->|HTTP/REST API| B
    A -->|HTTP/REST API| C
    B -->|REST API| C
    B --> F
    B --> G
    C --> D
    C --> E
    C --> G
    D --> E
```

### 架构说明

- **前端展示层**: Vue.js 3 + ECharts，提供用户交互界面和数据可视化
- **业务中台层**: Java + Spring Boot，处理用户、账户、策略等业务逻辑
- **量化引擎层**: Python + FastAPI，提供技术指标计算和回测功能
- **数据接入层**: 基于 AkShare 的高并发数据采集
- **数据存储层**: 多存储方案（Parquet/DuckDB 用于分析，MySQL 用于业务，Redis 用于缓存）

## 核心设计原则

- **领域驱动设计（DDD）**：Python 引擎层采用 Ports & Adapters 架构，领域逻辑（指标计算、回测引擎）不依赖外部实现
- **微服务通信**：Java 业务中台与 Python 量化引擎通过 REST API 通信
- **数据分层存储**：历史 K 线数据使用 Parquet 列式存储，配合 DuckDB 进行极速分析；业务数据存储在 MySQL；热点数据缓存至 Redis
- **前后端分离**：Vue.js 前端通过 REST API 与 Java 后端和 Python 引擎交互

## 功能特性

- ✅ **数据采集**: 基于 AkShare 的高并发 A 股数据采集，支持增量更新
- ✅ **技术指标**: 支持 SMA、EMA、RSI、MACD 等多种技术指标计算
- ✅ **策略回测**: 双均线交叉策略回测，支持自定义参数
- ✅ **数据可视化**: ECharts K 线图、资金曲线、技术指标图表
- ✅ **用户管理**: 用户注册、登录、JWT 认证
- ✅ **账户管理**: 模拟盘账户创建、充值、提现
- ✅ **策略管理**: 策略配置的增删改查
- ✅ **API 限流**: 基于 IP 和用户ID 的 API 限流保护
- ✅ **安全防护**: 输入验证、XSS 防护、SQL 注入防护
- ✅ **容器化部署**: Docker Compose 一键部署所有服务

## 快速开始

### 方式一：Docker Compose 部署（推荐）

**前置要求**: Docker 20.10+, Docker Compose 2.0+

```bash
# 1. 克隆项目
git clone <repository-url>
cd AlphaPulse

# 2. 配置环境变量（可选）
cp env.example .env
# 编辑 .env 文件，修改密码等配置
# 注意：生产环境必须修改所有默认密码和JWT密钥

# 3. 启动所有服务
docker-compose up -d --build

# 4. 查看服务状态
docker-compose ps

# 5. 查看日志
docker-compose logs -f
```

访问服务：
- 前端: http://localhost:5173
- Java 后端: http://localhost:8080/actuator/health
- Python 引擎 API 文档: http://localhost:8000/docs

### 方式二：本地开发部署

**前置要求**:
- Python 3.11+
- Java 17+
- Node.js 18+
- Docker & Docker Compose（用于 MySQL 和 Redis）

```bash
# 1. 启动基础设施
docker-compose up -d mysql redis

# 2. 启动 Python 引擎
cd python-engine
poetry install
poetry run uvicorn alphapulse.api.main:app --reload

# 3. 启动 Java 后端
cd java-backend
mvn spring-boot:run

# 4. 启动前端
cd vue-frontend
npm install
npm run dev
```

## 运行测试（含安全回归用例）

### Java 后端

```bash
cd java-backend
mvn test
```

指定运行安全相关用例（示例：XSS 文本校验）：

```bash
cd java-backend
mvn test -Dtest=StrategyControllerTest
```

JWT 认证测试说明见：`docs/jwt-testing-guide.md`

### Python 引擎

```bash
cd python-engine
poetry run pytest
```

指定运行“注入形态日期参数校验 + DuckDB 参数绑定”相关用例：

```bash
cd python-engine
poetry run pytest -q tests/integration/test_api.py tests/integration/test_storage.py
```

## 项目结构

```
AlphaPulse/
├── python-engine/          # Python 量化引擎层
├── java-backend/            # Java 业务中台层
├── vue-frontend/            # Vue.js 前端层
├── docs/                    # 项目文档
├── docker/                  # Docker 相关文件
└── docker-compose.yml       # Docker Compose 编排文件
```

## 开发计划

本项目按 6 个阶段逐步实施：

- [x] **Phase 1**: 基础设施与环境搭建
- [x] **Phase 2**: Python 高并发数据管道
- [x] **Phase 3**: Java 业务中台搭建
- [x] **Phase 4**: 核心量化引擎与 FastAPI
- [x] **Phase 5**: Vue 前端与 ECharts 可视化
- [x] **Phase 6**: 部署与工程化

详细计划请参考项目文档。

## 项目文档

- [架构设计文档](docs/architecture.md) - 系统架构设计和技术选型说明
- [API文档](docs/api.md) - 完整的 API 接口文档和使用示例
- [部署文档](docs/deployment.md) - Docker Compose 部署指南和故障排查
- [架构分析报告](docs/architecture-analysis.md) - 详细的系统架构分析和评估
- [TODO优先级计划](docs/TODO-PRIORITY-PLAN.md) - 代码优化任务清单和优先级

## 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

### 代码规范

- **Python**: 遵循 PEP 8，使用 Black 格式化，Ruff 检查
- **Java**: 遵循 Google Java Style Guide
- **Vue**: 遵循 Vue.js 官方风格指南
- **提交信息**: 使用清晰的提交信息，遵循 Conventional Commits

### 测试要求

- 新功能必须包含单元测试
- 所有测试必须通过
- 代码覆盖率不低于 70%

## 许可证

本项目采用 MIT 许可证。详见 [LICENSE](LICENSE) 文件。

## 免责声明

**重要提示**：本项目仅用于学习和研究目的，不构成任何投资建议。股票投资有风险，请谨慎决策。

本项目提供的所有数据、指标和回测结果仅供参考，不保证其准确性或完整性。使用者应当自行承担使用本项目的所有风险。

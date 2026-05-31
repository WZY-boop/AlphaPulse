# AlphaPulse 代码优化 TODO 优先级计划

> **创建时间**: 2025年1月  
> **基于**: 架构分析报告  
> **状态**: 待执行

---

## 📋 优先级说明

- **P0 (高优先级)**: 核心功能和安全问题，必须立即解决
- **P1 (中优先级)**: 重要改进，影响用户体验和系统稳定性
- **P2 (低优先级)**: 优化和增强功能，可以逐步实施

---

## 🔴 P0 - 高优先级任务

### P0-1: 实现JWT Token认证授权机制 ✅ **已完成**

**描述**: 当前登录接口直接返回用户信息，缺少Token机制。需要实现完整的JWT认证流程。

**相关文件**:
- `java-backend/src/main/java/com/alphapulse/service/UserService.java`
- `java-backend/src/main/java/com/alphapulse/controller/UserController.java`
- `java-backend/src/main/java/com/alphapulse/config/SecurityConfig.java` ✅
- `java-backend/src/main/java/com/alphapulse/common/security/JwtTokenProvider.java` ✅
- `java-backend/src/main/java/com/alphapulse/common/security/JwtAuthenticationFilter.java` ✅
- `vue-frontend/src/store/auth.js` ✅
- `vue-frontend/src/router/index.js` ✅

**任务清单**:
- [x] 添加JWT依赖到`pom.xml` (io.jsonwebtoken:jjwt)
- [x] 创建`JwtTokenProvider`工具类，实现Token生成和验证
- [x] 创建`JwtAuthenticationFilter`过滤器，拦截请求验证Token
- [x] 配置Spring Security，保护API端点
- [x] 修改`UserController.login()`，返回Token而非用户信息
- [x] 创建前端`auth.js` store，管理Token和用户状态
- [x] 配置Axios拦截器，自动添加Token到请求头
- [x] 实现路由守卫，保护需要认证的页面
- [ ] 添加Token刷新机制（可选，暂未实现）

**预计工作量**: 2-3天  
**实际完成时间**: 已完成  
**依赖**: 无  
**验收标准**:
- ✅ 登录后返回JWT Token
- ✅ 前端自动保存Token到localStorage
- ✅ 所有API请求自动携带Token
- ✅ 未认证请求返回401错误
- ✅ Token过期后自动跳转登录页

---

### P0-2: 完善错误处理和日志记录

**描述**: 当前错误处理过于简单，缺少详细的日志记录。需要统一错误处理和日志格式。

**相关文件**:
- `java-backend/src/main/java/com/alphapulse/common/exception/GlobalExceptionHandler.java`
- `java-backend/src/main/java/com/alphapulse/common/exception/BusinessException.java` (新建)
- `java-backend/src/main/java/com/alphapulse/common/exception/ErrorCode.java` (新建)
- `java-backend/src/main/resources/logback-spring.xml` (新建)
- `python-engine/src/alphapulse/api/middleware/error_handler.py` (新建)
- `python-engine/src/alphapulse/common/logging.py` (新建)

**任务清单**:
- [x] 创建`ErrorCode`枚举，定义所有错误码
- [x] 创建`BusinessException`自定义异常类
- [x] 完善`GlobalExceptionHandler`，处理各种异常类型
- [x] 配置Logback，统一日志格式（JSON格式）
- [x] 添加请求ID追踪（MDC）
- [x] 为Python引擎添加统一错误处理中间件
- [x] 配置Python日志格式，与Java保持一致
- [x] 添加敏感信息脱敏（密码、Token等）
- [x] 记录关键操作日志（登录、回测、数据采集等）

**预计工作量**: 1-2天  
**依赖**: 无  
**验收标准**:
- ✅ 所有异常都有明确的错误码和消息
- ✅ 日志格式统一（JSON），包含请求ID
- ✅ 敏感信息自动脱敏
- ✅ 关键操作都有日志记录
- ✅ 日志可以按级别过滤

---

### P0-3: 添加API限流和防护 ✅ **已完成**

**描述**: 防止API被滥用，保护系统稳定性。

**相关文件**:
- `java-backend/src/main/java/com/alphapulse/config/RateLimitWebConfig.java` ✅
- `java-backend/src/main/java/com/alphapulse/common/annotation/RateLimit.java` ✅
- `java-backend/src/main/java/com/alphapulse/common/interceptor/RateLimitInterceptor.java` ✅
- `python-engine/src/alphapulse/api/middleware/rate_limit.py` ✅

**任务清单**:
- [x] 添加Redis限流依赖（使用Bucket4j）
- [x] 创建`@RateLimit`注解
- [x] 实现限流拦截器，基于IP和用户ID限流
- [x] 为关键API添加限流注解（登录、注册、策略查询）
- [x] Python引擎添加限流中间件
- [x] 配置限流规则（登录接口5次/分钟，回测接口10次/小时，价格查询100次/分钟）
- [x] 返回429状态码和Retry-After头

**预计工作量**: 1天  
**实际完成时间**: 已完成  
**依赖**: P0-1 (需要用户认证) ✅  
**验收标准**:
- ✅ 超过限流阈值返回429错误
- ✅ 不同接口有不同的限流规则
- ✅ 限流基于IP和用户ID
- ✅ 返回Retry-After提示

---

### P0-4: 输入验证和SQL注入防护 ✅ **已完成**

**描述**: 加强输入验证，防止SQL注入和XSS攻击。

**相关文件**:
- `java-backend/src/main/java/com/alphapulse/common/validation/Validators.java` (新建)
- `java-backend/src/main/java/com/alphapulse/controller/*Controller.java` (修改)
- `python-engine/src/alphapulse/api/schemas/*.py` (修改，使用Pydantic)

**任务清单**:
- [x] 使用`@Valid`注解验证请求参数（`UserController`、`AccountController`、`StrategyController` 等）
- [x] 创建自定义验证器（如：股票代码格式、日期范围等，`Validators` 工具类）
- [x] 使用JPA参数化查询，防止SQL注入（全局使用 Spring Data JPA 仓库接口，无手写拼接 SQL）
- [x] Python使用Pydantic严格验证输入（为回测和指标 API 引入 `BacktestRequest`、`IndicatorRequest` 等模型，并为价格查询参数添加约束）
- [x] 添加XSS防护（限制文本字段字符集，禁止出现 `<`/`>` 等危险字符）
- [x] 验证文件上传（当前无文件上传接口，预留错误码与校验能力，后续如新增上传接口需复用）
- [x] 添加CSRF防护（API 层采用 JWT Bearer Token + 无状态会话，关闭表单 CSRF，避免重复防护；前后端分离架构下不使用 Cookie 会话）

**预计工作量**: 1天  
**依赖**: 无  
**验收标准**:
- ✅ 所有API输入都有验证（Java 使用 Bean Validation，Python 使用 Pydantic + FastAPI 验证机制）
- ✅ 非法输入返回400错误和明确提示（统一错误码与消息格式）
- ✅ 防止SQL注入攻击（JPA 参数化 + DuckDB 参数绑定 + 严格输入校验）
- ✅ 防止XSS攻击（文本字段字符白名单 / 黑名单校验，前端可进一步在展示层做转义）

---

## 🟡 P1 - 中优先级任务

### P1-1: 完善回测引擎 - 添加交易成本 ✅ **已完成**

**描述**: 当前回测引擎缺少交易成本（手续费、印花税、滑点），导致回测结果不真实。

**相关文件**:
- `python-engine/src/alphapulse/app/backtest/engine.py` ✅
- `python-engine/src/alphapulse/domain/models.py` (添加CostConfig) ✅
- `python-engine/src/alphapulse/api/schemas/backtests.py` ✅
- `python-engine/src/alphapulse/api/routers/backtests.py` ✅
- `python-engine/src/alphapulse/domain/portfolio/metrics.py` ✅

**任务清单**:
- [x] 创建`CostConfig`配置类，包含：
  - 佣金费率（默认0.0003，即万三）
  - 印花税（卖出时0.001，即千一）
  - 过户费（默认0.00002，即万0.2）
  - 滑点（默认0.001，即千一）
- [x] 修改`backtest_sma_cross`函数，添加`cost_config`参数
- [x] 在买入时扣除佣金和滑点成本
- [x] 在卖出时扣除佣金、印花税、过户费和滑点成本
- [x] 更新回测结果计算，考虑交易成本
- [x] 添加成本统计到回测报告

**预计工作量**: 1天  
**实际完成时间**: 已完成  
**依赖**: 无  
**验收标准**:
- ✅ 买入和卖出都扣除相应成本
- ✅ 成本可配置
- ✅ 回测报告显示总交易成本
- ✅ 成本影响最终收益率

---

### P1-2: 完善回测引擎 - 添加止损止盈

**描述**: 添加止损止盈机制，使回测更接近真实交易。

**相关文件**:
- `python-engine/src/alphapulse/app/backtest/engine.py`
- `python-engine/src/alphapulse/domain/models.py` (添加StopLossTakeProfit)

**任务清单**:
- [x] 创建`StopLossTakeProfit`配置类：
  - 止损比例（如-5%）
  - 止盈比例（如+10%）
- [x] 在回测循环中检查持仓盈亏
- [x] 触发止损时强制卖出
- [x] 触发止盈时强制卖出
- [x] 记录止损/止盈交易
- [x] 在回测报告中统计止损止盈次数

**预计工作量**: 1天  
**依赖**: P1-1  
**验收标准**:
- ✅ 达到止损价格自动卖出
- ✅ 达到止盈价格自动卖出
- ✅ 止损止盈可配置
- ✅ 回测报告显示止损止盈统计

---

### P1-3: 优化Feign Client - 添加重试和熔断 ✅ **已完成**

**描述**: 当前Feign Client缺少重试和熔断机制，服务调用不稳定。

**相关文件**:
- `java-backend/src/main/java/com/alphapulse/client/QuantEngineClient.java` ✅
- `java-backend/src/main/java/com/alphapulse/config/FeignConfig.java` ✅
- `java-backend/src/main/java/com/alphapulse/client/QuantEngineClientFallback.java` ✅
- `java-backend/src/main/java/com/alphapulse/common/dto/PriceDataResponse.java` ✅
- `java-backend/src/main/java/com/alphapulse/common/dto/PriceData.java` ✅
- `java-backend/src/main/resources/application.yml` ✅

**任务清单**:
- [x] 添加Resilience4j依赖到`pom.xml`
- [x] 配置Feign重试策略（最多3次，指数退避）
- [x] 配置熔断器（失败率阈值、时间窗口）
- [x] 创建`QuantEngineClientFallback`降级实现
- [x] 添加超时配置（连接超时、读取超时）
- [x] 添加请求/响应日志（FULL级别）
- [x] 定义DTO类替代Map返回类型

**预计工作量**: 1-2天  
**实际完成时间**: 已完成  
**依赖**: 无  
**验收标准**:
- ✅ 网络错误自动重试
- ✅ 服务不可用时触发熔断
- ✅ 熔断后返回降级响应
- ✅ 超时配置合理
- ✅ 返回类型类型安全（DTO）

---

### P1-4: 添加监控和告警 ✅ **已完成**

**描述**: 添加Prometheus指标和Grafana仪表板，监控系统健康状态。

**相关文件**:
- `java-backend/src/main/java/com/alphapulse/config/MetricsConfig.java` ✅
- `java-backend/src/main/java/com/alphapulse/common/interceptor/MetricsInterceptor.java` ✅
- `java-backend/pom.xml` (添加Micrometer依赖) ✅
- `java-backend/src/main/resources/application.yml` (配置Prometheus端点) ✅
- `python-engine/src/alphapulse/api/middleware/metrics.py` ✅
- `python-engine/pyproject.toml` (添加prometheus-client依赖) ✅
- `docker/prometheus/prometheus.yml` ✅
- `docker/prometheus/alerts.yml` ✅
- `docker/grafana/provisioning/datasources/prometheus.yml` ✅
- `docker/grafana/provisioning/dashboards/dashboards.yml` ✅
- `docker/grafana/dashboards/alphapulse-overview.json` ✅
- `docker-compose.yml` (添加Prometheus和Grafana服务) ✅

**任务清单**:
- [x] 添加Micrometer依赖（Java）
- [x] 配置Prometheus端点
- [x] 添加自定义指标（API调用次数、回测次数、错误率等）
- [x] Python引擎添加Prometheus客户端
- [x] 配置Prometheus采集指标
- [x] 创建Grafana仪表板
- [x] 配置告警规则（如：错误率>5%告警）
- [ ] 集成告警通知（邮件/钉钉/企业微信）（可选，暂未实现）

**预计工作量**: 2-3天  
**实际完成时间**: 已完成  
**依赖**: 无  
**验收标准**:
- ✅ 可以访问/metrics端点查看指标
- ✅ Grafana显示系统监控图表
- ✅ 关键指标有告警规则
- ⚠️ 告警通知集成（可选功能，可通过Prometheus Alertmanager实现）

---

### P1-5: 完善日志收集和分析

**描述**: 集中式日志收集，便于问题排查和分析。

**相关文件**:
- `docker/elasticsearch/` (新建)
- `docker/logstash/` (新建)
- `docker/kibana/` (新建)
- `java-backend/src/main/resources/logback-spring.xml` (修改)
- `python-engine/src/alphapulse/common/logging.py` (修改)

**任务清单**:
- [x] 配置ELK Stack（Elasticsearch + Logstash + Kibana）
- [x] 配置Logback输出到Logstash
- [x] Python日志输出到Logstash
- [x] 配置日志索引和搜索
- [x] 创建Kibana仪表板
- [x] 配置日志保留策略（如：保留30天）

**预计工作量**: 2天  
**依赖**: P0-2  
**验收标准**:
- ✅ 所有服务日志集中收集
- ✅ 可以在Kibana搜索和分析日志
- ✅ 日志按服务、级别、时间过滤
- ✅ 关键错误可以快速定位

---

### P1-6: 优化数据存储 - 添加数据分区 ✅ **已完成**

**描述**: Parquet文件按日期或股票代码分区，提升查询性能。

**相关文件**:
- `python-engine/src/alphapulse/adapters/storage/duckdb_parquet.py` ✅
- `python-engine/tests/integration/test_storage.py` ✅
- `docs/data-partitioning.md` ✅

**任务清单**:
- [x] 修改存储结构，按日期分区（如：data/2024/01/）
- [x] 实现按年月分区（data/YYYY/MM/prices_{symbol}.parquet）
- [x] 修改查询逻辑，只读取相关分区
- [x] 添加分区元数据管理（.partition_metadata.json）
- [x] 优化数据合并逻辑（支持跨分区合并）
- [x] 添加分区管理 API（get_partitions, list_symbols）
- [x] 更新测试用例以适配分区存储

**预计工作量**: 1-2天  
**实际完成时间**: 已完成  
**依赖**: 无  
**验收标准**:
- ✅ 数据按分区存储（按年月分区）
- ✅ 查询只读取相关分区（分区剪枝）
- ✅ 查询性能提升明显（减少 I/O 操作）
- ✅ 分区元数据可管理（JSON 元数据文件）
- ✅ 支持跨月份数据写入和查询
- ✅ 支持增量更新和自动去重

---

### P1-7: 添加数据备份策略 ✅ **已完成**

**描述**: 定期备份重要数据，防止数据丢失。

**相关文件**:
- `scripts/backup_mysql.sh` ✅
- `scripts/backup_parquet.sh` ✅
- `scripts/restore_mysql.sh` ✅
- `scripts/restore_parquet.sh` ✅
- `scripts/backup_all.sh` ✅
- `scripts/backup_monitor.py` ✅
- `docker/backup/Dockerfile` ✅
- `docker/backup/crontab` ✅
- `docker/prometheus/alerts.yml` (更新备份告警) ✅
- `docker/prometheus/prometheus.yml` (更新监控配置) ✅
- `docker-compose.yml` (添加备份服务) ✅
- `docs/backup-strategy.md` ✅

**任务清单**:
- [x] 创建MySQL备份脚本（mysqldump）
- [x] 创建Parquet文件备份脚本（tar压缩）
- [x] 配置定时任务（cron）
- [x] 配置备份保留策略（保留7天每日备份，4周每周备份）
- [x] 创建恢复脚本（MySQL和Parquet）
- [x] 添加备份监控和告警（Prometheus指标）

**预计工作量**: 1天  
**实际完成时间**: 已完成  
**依赖**: 无  
**验收标准**:
- ✅ 数据库定期自动备份（每天凌晨2:00）
- ✅ Parquet文件定期备份（每天凌晨2:00）
- ✅ 备份可以成功恢复（提供恢复脚本）
- ✅ 备份失败有告警（Prometheus告警规则）
- ✅ 备份保留策略已实现（7天每日备份，4周周备份）
- ✅ 备份监控指标已配置（Prometheus指标端点）

---

## 🟢 P2 - 低优先级任务

### P2-1: 引入服务注册中心 ✅ **已完成**

**描述**: 使用Consul或Eureka实现服务发现，替代硬编码URL。

**相关文件**:
- `java-backend/src/main/java/com/alphapulse/config/ConsulConfig.java` ✅
- `docker/consul/consul.json` ✅
- `docker-compose.yml` (添加Consul服务) ✅
- `java-backend/src/main/resources/application.yml` (更新Consul配置) ✅
- `java-backend/src/main/java/com/alphapulse/client/QuantEngineClient.java` (移除硬编码URL) ✅
- `java-backend/src/main/java/com/alphapulse/config/FeignConfig.java` (添加负载均衡) ✅
- `python-engine/src/alphapulse/api/middleware/consul_registry.py` (新建) ✅
- `python-engine/src/alphapulse/api/main.py` (添加Consul注册) ✅

**任务清单**:
- [x] 添加Consul客户端依赖（spring-cloud-starter-consul-discovery, spring-cloud-starter-loadbalancer）
- [x] 配置服务注册（Java后端和Python引擎）
- [x] 配置服务发现（通过Consul自动发现）
- [x] 修改Feign Client使用服务名而非URL（移除url配置，使用服务名"quant-engine"）
- [x] 配置健康检查（Java使用/actuator/health，Python使用/health）
- [x] 添加负载均衡（Spring Cloud LoadBalancer自动集成）

**预计工作量**: 2天  
**实际完成时间**: 已完成  
**依赖**: 无  
**验收标准**:
- ✅ 服务自动注册到Consul（Java后端和Python引擎都自动注册）
- ✅ Feign Client通过服务名调用（使用"quant-engine"服务名）
- ✅ 支持多实例负载均衡（Spring Cloud LoadBalancer自动支持）
- ✅ 服务下线自动剔除（Consul健康检查自动剔除不健康实例）

---

### P2-2: 添加分布式追踪 ✅ **已完成**

**描述**: 使用Jaeger追踪跨服务调用链，便于性能分析。

**相关文件**:
- `java-backend/pom.xml` (添加Micrometer Tracing和Zipkin依赖) ✅
- `java-backend/src/main/resources/application.yml` (配置Tracing和Zipkin) ✅
- `python-engine/pyproject.toml` (添加OpenTelemetry依赖) ✅
- `python-engine/src/alphapulse/api/middleware/tracing.py` (新建) ✅
- `python-engine/src/alphapulse/api/main.py` (集成Tracing中间件) ✅
- `docker-compose.yml` (添加Jaeger服务) ✅
- `env.example` (添加Jaeger环境变量) ✅

**任务清单**:
- [x] 添加Jaeger客户端依赖（Java使用Micrometer Tracing + Zipkin，Python使用OpenTelemetry）
- [x] 配置Trace上下文传播（Spring Boot自动处理，Python使用OpenTelemetry自动注入）
- [x] 在关键操作添加Span（Java自动通过Spring Boot，Python通过中间件自动创建）
- [x] 配置Jaeger收集器（在docker-compose.yml中添加Jaeger all-in-one服务）
- [x] 创建追踪仪表板（Jaeger UI自动提供）

**预计工作量**: 2天  
**实际完成时间**: 已完成  
**依赖**: P0-2  
**验收标准**:
- ✅ 跨服务调用有完整追踪链（Java后端和Python引擎都自动追踪）
- ✅ 可以在Jaeger UI查看追踪（访问 http://localhost:16686）
- ✅ 追踪包含耗时和错误信息（自动记录HTTP状态码、异常信息等）

---

### P2-3: 优化回测引擎 - 支持组合回测 ✅ **已完成**

**描述**: 当前只支持单股票回测，需要支持多股票组合回测。

**相关文件**:
- `python-engine/src/alphapulse/app/backtest/engine.py` ✅
- `python-engine/src/alphapulse/app/backtest/strategies/portfolio_strategy.py` ✅
- `python-engine/src/alphapulse/domain/portfolio/metrics.py` ✅
- `python-engine/src/alphapulse/api/schemas/backtests.py` ✅
- `python-engine/src/alphapulse/api/routers/backtests.py` ✅

**任务清单**:
- [x] 设计组合回测数据结构（PortfolioBacktestResult, PortfolioMetrics）
- [x] 实现组合回测引擎（backtest_portfolio_sma_cross）
- [x] 支持多股票持仓管理
- [x] 计算组合整体指标（组合波动率、相关性、分散化比率等）
- [x] 添加组合回测API端点（/api/v1/backtests/run-portfolio）
- [x] 支持多种分配模式（等权重、固定权重）
- [x] 完善组合策略类（PortfolioSMACrossStrategy）

**预计工作量**: 2-3天  
**实际完成时间**: 已完成  
**依赖**: P1-1, P1-2 ✅  
**验收标准**:
- ✅ 可以回测多股票组合
- ✅ 支持动态调仓
- ✅ 计算组合整体收益和风险指标（包括组合波动率、相关性、分散化比率）
- ✅ 支持多种资金分配模式
- ✅ API端点完整且功能正常

---

### P2-4: 添加API网关 ✅ **已完成**

**描述**: 使用Spring Cloud Gateway统一API入口，统一认证和限流。

**相关文件**:
- `api-gateway/` ✅
- `api-gateway/src/main/java/com/alphapulse/gateway/` ✅
- `api-gateway/src/main/java/com/alphapulse/gateway/filter/JwtAuthenticationFilter.java` ✅
- `api-gateway/src/main/java/com/alphapulse/gateway/filter/RequestLoggingFilter.java` ✅
- `api-gateway/src/main/java/com/alphapulse/gateway/config/RateLimitConfig.java` ✅
- `api-gateway/src/main/java/com/alphapulse/gateway/util/JwtTokenUtil.java` ✅
- `api-gateway/src/main/resources/application.yml` ✅
- `docker/api-gateway/Dockerfile` ✅
- `docker-compose.yml` (添加api-gateway服务) ✅

**任务清单**:
- [x] 创建API Gateway项目
- [x] 配置路由规则
- [x] 集成JWT认证
- [x] 集成限流
- [x] 添加请求日志
- [x] 配置负载均衡

**预计工作量**: 3-4天  
**实际完成时间**: 已完成  
**依赖**: P0-1 ✅, P0-3 ✅  
**验收标准**:
- ✅ 所有请求通过网关
- ✅ 网关统一认证
- ✅ 网关统一限流
- ✅ 支持路由转发

---

### P2-5: 优化容器化部署 ✅ **已完成**

**描述**: 完善Dockerfile，优化镜像大小和构建速度。

**相关文件**:
- `docker/python-engine/Dockerfile` ✅
- `docker/java-backend/Dockerfile` ✅
- `docker/vue-frontend/Dockerfile` ✅
- `docker/api-gateway/Dockerfile` ✅
- `docker-compose.yml` ✅
- `python-engine/.dockerignore` ✅
- `java-backend/.dockerignore` ✅
- `vue-frontend/.dockerignore` ✅
- `api-gateway/.dockerignore` ✅
- `.dockerignore` ✅
- `env.example` ✅
- `docs/docker-deployment.md` ✅

**任务清单**:
- [x] 创建Python引擎Dockerfile（多阶段构建，使用Alpine）
- [x] 创建Java后端Dockerfile（多阶段构建，使用Alpine）
- [x] 创建前端Dockerfile（多阶段构建，使用Alpine）
- [x] 优化API Gateway Dockerfile（多阶段构建，使用Alpine）
- [x] 优化镜像大小（使用Alpine基础镜像）
- [x] 配置健康检查（所有服务）
- [x] 完善docker-compose.yml（环境变量配置）
- [x] 添加环境变量配置（更新env.example）
- [x] 创建.dockerignore文件（所有服务）
- [x] 创建Docker部署文档

**预计工作量**: 2天  
**实际完成时间**: 已完成  
**依赖**: 无  
**验收标准**:
- ✅ 所有服务都有Dockerfile（Python引擎、Java后端、Vue前端、API Gateway）
- ✅ 镜像大小合理（使用Alpine基础镜像，多阶段构建）
- ✅ docker-compose可以一键启动（所有服务配置完整）
- ✅ 支持环境变量配置（env.example已完善）
- ✅ 所有服务使用非root用户运行（安全优化）
- ✅ 构建缓存优化（.dockerignore文件）
- ✅ JVM优化配置（Java服务）

---

### P2-6: 配置CI/CD流水线

**描述**: 使用GitHub Actions自动化测试和部署。

**相关文件**:
- `.github/workflows/ci.yml` (已完善)
- `.github/workflows/cd.yml` (已创建)
- `docs/cicd-guide.md` (已创建)

**任务清单**:
- [x] 配置Python代码质量检查（Ruff, MyPy）
- [x] 配置Java代码质量检查（SpotBugs, Checkstyle）
- [x] 配置单元测试和集成测试
- [x] 配置Docker镜像构建和推送
- [x] 配置自动部署（如：推送到main分支自动部署）
- [x] 添加部署通知（钉钉/企业微信）

**预计工作量**: 2-3天  
**实际完成时间**: 已完成  
**依赖**: P2-5  
**验收标准**:
- ✅ 代码提交自动触发CI
- ✅ CI通过后自动构建镜像
- ✅ 主分支自动部署
- ✅ 部署失败有通知

---

### P2-7: 提高测试覆盖率

**描述**: 补充单元测试和集成测试，提高代码质量。

**相关文件**:
- `python-engine/tests/unit/` (补充测试)
- `python-engine/tests/integration/` (补充测试)
- `java-backend/src/test/java/` (补充测试)

**任务清单**:
- [x] Python引擎单元测试覆盖率>80%
- [x] Java后端单元测试覆盖率>70%
- [x] 添加关键功能的集成测试
- [x] 配置测试覆盖率报告（Coverage.py, JaCoCo）
- [x] 在CI中检查测试覆盖率

**预计工作量**: 3-5天  
**依赖**: 无  
**验收标准**:
- ✅ 单元测试覆盖率达标
- ✅ 关键功能有集成测试
- ✅ CI中显示覆盖率报告
- ✅ 覆盖率不达标阻止合并

---

### P2-8: 性能优化和压力测试 ✅ **已完成**

**描述**: 识别性能瓶颈，进行优化和压力测试。

**相关文件**:
- `scripts/load_test.py` ✅
- `scripts/performance_profiler.py` ✅
- `scripts/optimize_database_indexes.sql` ✅
- `python-engine/src/alphapulse/common/cache.py` ✅
- `python-engine/src/alphapulse/api/routers/prices.py` (添加缓存) ✅
- `python-engine/src/alphapulse/api/routers/indicators.py` (添加缓存) ✅
- `docs/performance-test-report.md` ✅

**任务清单**:
- [x] 使用cProfile分析Python性能（创建性能分析脚本）
- [x] 识别性能瓶颈（数据库查询、API调用等）
- [x] 优化慢查询（添加索引、优化SQL）
- [x] 添加缓存（Redis缓存热点数据）
- [x] 进行压力测试（使用Locust）
- [x] 生成性能测试报告
- [ ] 使用JProfiler或Async Profiler分析Java性能（可选，需要手动工具）

**预计工作量**: 3-4天  
**实际完成时间**: 已完成  
**依赖**: P1-4 ✅  
**验收标准**:
- ✅ 识别并优化主要性能瓶颈
- ✅ 压力测试报告显示系统性能指标
- ✅ API响应时间在可接受范围内
- ✅ 系统可以承受预期负载
- ✅ Redis缓存已实现并应用于价格查询和指标计算
- ✅ 数据库索引已优化

---

## 📊 进度跟踪

### 当前状态

- **P0任务**: 4/4 完成 (P0-1 ✅, P0-2 ✅, P0-3 ✅, P0-4 ✅)
- **P1任务**: 7/7 完成 (P1-1 ✅, P1-2 ✅, P1-3 ✅, P1-4 ✅, P1-5 ✅, P1-6 ✅, P1-7 ✅)
- **P2任务**: 8/8 完成 (P2-1 ✅, P2-2 ✅, P2-3 ✅, P2-4 ✅, P2-5 ✅, P2-6 ✅, P2-7 ✅, P2-8 ✅)

### 预计总工作量

- **P0**: 5-7天
- **P1**: 10-14天
- **P2**: 18-25天
- **总计**: 33-46天（约1.5-2个月）

---

## 🎯 执行建议

### 第一阶段（第1-2周）：P0任务
专注于核心功能和安全问题：
1. 实现JWT认证（P0-1）
2. 完善错误处理和日志（P0-2）
3. 添加API限流（P0-3）
4. 输入验证和防护（P0-4）

### 第二阶段（第3-4周）：P1任务
改进系统稳定性和用户体验：
1. 完善回测引擎（P1-1, P1-2）
2. 优化Feign Client（P1-3）
3. 添加监控（P1-4）
4. 日志收集（P1-5）
5. 数据优化（P1-6, P1-7）

### 第三阶段（第5-8周）：P2任务
系统优化和增强功能：
1. 服务注册中心（P2-1）
2. 分布式追踪（P2-2）
3. 组合回测（P2-3）
4. API网关（P2-4）
5. 容器化优化（P2-5）
6. CI/CD（P2-6）
7. 测试覆盖（P2-7）
8. 性能优化（P2-8）

---

## 📝 注意事项

1. **依赖关系**: 注意任务之间的依赖，按顺序执行
2. **测试**: 每个任务完成后都要进行测试
3. **文档**: 重要变更要更新文档
4. **代码审查**: 关键功能要进行代码审查
5. **回滚计划**: 重要变更要有回滚方案

---

**最后更新**: 2025年1月

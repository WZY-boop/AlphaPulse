# Docker 容器化部署指南

本文档介绍如何使用 Docker 和 Docker Compose 部署 AlphaPulse 系统。

## 📋 目录

- [前置要求](#前置要求)
- [快速开始](#快速开始)
- [环境配置](#环境配置)
- [构建和运行](#构建和运行)
- [服务说明](#服务说明)
- [镜像优化说明](#镜像优化说明)
- [故障排查](#故障排查)

## 前置要求

- Docker Engine 20.10+
- Docker Compose 2.0+
- 至少 8GB 可用内存
- 至少 20GB 可用磁盘空间

## 快速开始

### 1. 克隆项目

```bash
git clone <repository-url>
cd AlphaPulse
```

### 2. 配置环境变量

```bash
cp env.example .env
# 编辑 .env 文件，修改必要的配置（如密码、密钥等）
```

### 3. 启动所有服务

```bash
docker-compose up -d
```

### 4. 查看服务状态

```bash
docker-compose ps
```

### 5. 查看日志

```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f java-backend
docker-compose logs -f python-engine
docker-compose logs -f api-gateway
```

### 6. 停止服务

```bash
docker-compose down
```

### 7. 停止并删除数据卷

```bash
docker-compose down -v
```

## 环境配置

### 必需的环境变量

在 `.env` 文件中配置以下必需的环境变量：

#### 数据库配置
- `MYSQL_ROOT_PASSWORD`: MySQL root 密码
- `MYSQL_DATABASE`: 数据库名称（默认：alphapulse）
- `MYSQL_USER`: 数据库用户（默认：alphapulse）
- `MYSQL_PASSWORD`: 数据库密码

#### JWT 配置
- `JWT_SECRET`: JWT 密钥（至少 32 个字符，建议使用随机生成的强密钥）
  ```bash
  # 生成方式
  openssl rand -base64 32
  ```
- `JWT_EXPIRATION`: Token 过期时间（毫秒，默认：86400000，即 24 小时）

#### 服务端口配置
- `JAVA_BACKEND_PORT`: Java 后端端口（默认：8080）
- `PYTHON_ENGINE_PORT`: Python 引擎端口（默认：8000）
- `API_GATEWAY_PORT`: API 网关端口（默认：8081）
- `VUE_FRONTEND_PORT`: 前端端口（默认：5173）

### 可选的环境变量

其他环境变量请参考 `env.example` 文件中的详细说明。

## 构建和运行

### 构建所有镜像

```bash
docker-compose build
```

### 构建特定服务镜像

```bash
docker-compose build java-backend
docker-compose build python-engine
docker-compose build api-gateway
docker-compose build vue-frontend
```

### 启动特定服务

```bash
# 启动基础服务（MySQL, Redis, Consul）
docker-compose up -d mysql redis consul

# 启动应用服务
docker-compose up -d java-backend python-engine api-gateway vue-frontend

# 启动监控服务
docker-compose up -d prometheus grafana

# 启动日志服务
docker-compose up -d elasticsearch logstash kibana
```

### 重新构建并启动

```bash
docker-compose up -d --build
```

## 服务说明

### 核心服务

| 服务 | 端口 | 说明 |
|------|------|------|
| api-gateway | 8081 | API 网关，统一入口 |
| java-backend | 8080 | Java 后端服务 |
| python-engine | 8000 | Python 量化引擎 |
| vue-frontend | 5173 | Vue 前端应用 |

### 基础设施服务

| 服务 | 端口 | 说明 |
|------|------|------|
| mysql | 3306 | MySQL 数据库 |
| redis | 6379 | Redis 缓存 |
| consul | 8500 | Consul 服务注册中心 |

### 监控服务

| 服务 | 端口 | 说明 |
|------|------|------|
| prometheus | 9090 | Prometheus 监控 |
| grafana | 3000 | Grafana 可视化 |
| jaeger | 16686 | Jaeger 分布式追踪 |

### 日志服务

| 服务 | 端口 | 说明 |
|------|------|------|
| elasticsearch | 9200 | Elasticsearch 日志存储 |
| logstash | 5000, 5001 | Logstash 日志收集 |
| kibana | 5601 | Kibana 日志可视化 |

### 其他服务

| 服务 | 端口 | 说明 |
|------|------|------|
| backup-service | 9091 | 备份服务（指标端口） |

## 镜像优化说明

### 多阶段构建

所有服务的 Dockerfile 都采用多阶段构建，以减小最终镜像大小：

1. **构建阶段**：安装构建工具和依赖，编译/构建应用
2. **运行阶段**：只包含运行时依赖和构建产物

### 镜像大小优化

- **Python 引擎**：使用 `python:3.11-alpine` 基础镜像（约 50MB）
- **Java 后端**：使用 `eclipse-temurin:17-jre-alpine` 基础镜像（约 200MB）
- **API Gateway**：使用 `eclipse-temurin:17-jre-alpine` 基础镜像（约 200MB）
- **Vue 前端**：使用 `nginx:alpine` 基础镜像（约 25MB）

### 构建缓存优化

- 使用 `.dockerignore` 排除不必要的文件
- 先复制依赖文件（`pom.xml`, `package.json`, `pyproject.toml`），再复制源代码
- 利用 Docker 层缓存，减少重复构建时间

### 安全优化

- 所有服务都使用非 root 用户运行
- 最小化运行时依赖
- 定期更新基础镜像

### JVM 优化

Java 服务使用以下 JVM 参数优化：

```bash
-XX:+UseContainerSupport      # 容器感知
-XX:MaxRAMPercentage=75.0     # 限制内存使用
-XX:+UseG1GC                  # 使用 G1 垃圾收集器
-XX:+UseStringDeduplication   # 字符串去重
```

## 故障排查

### 服务无法启动

1. **检查日志**
   ```bash
   docker-compose logs <service-name>
   ```

2. **检查服务健康状态**
   ```bash
   docker-compose ps
   ```

3. **检查端口占用**
   ```bash
   # Linux/Mac
   netstat -tulpn | grep <port>
   
   # Windows
   netstat -ano | findstr <port>
   ```

### 数据库连接失败

1. **检查 MySQL 服务是否启动**
   ```bash
   docker-compose ps mysql
   ```

2. **检查数据库配置**
   ```bash
   # 查看环境变量
   docker-compose config | grep MYSQL
   ```

3. **检查网络连接**
   ```bash
   docker-compose exec java-backend ping mysql
   ```

### 镜像构建失败

1. **清理构建缓存**
   ```bash
   docker-compose build --no-cache
   ```

2. **检查 Dockerfile 语法**
   ```bash
   docker build -f docker/<service>/Dockerfile .
   ```

3. **检查磁盘空间**
   ```bash
   docker system df
   ```

### 内存不足

如果遇到内存不足的问题：

1. **减少服务实例数**
   ```bash
   # 在 docker-compose.yml 中注释掉不需要的服务
   ```

2. **调整服务内存限制**
   ```yaml
   services:
     java-backend:
       deploy:
         resources:
           limits:
             memory: 2G
   ```

3. **清理未使用的资源**
   ```bash
   docker system prune -a
   ```

### 数据持久化

所有数据都存储在 Docker 卷中：

- `mysql_data`: MySQL 数据
- `redis_data`: Redis 数据
- `python_data`: Python 引擎数据（Parquet、DuckDB）
- `prometheus_data`: Prometheus 数据
- `grafana_data`: Grafana 数据
- `elasticsearch_data`: Elasticsearch 数据
- `kibana_data`: Kibana 数据
- `backup_data`: 备份数据

### 备份和恢复

参考 `docs/backup-strategy.md` 了解备份和恢复策略。

## 生产环境部署建议

1. **使用 HTTPS**：配置反向代理（如 Nginx）并启用 SSL/TLS
2. **使用强密码**：所有密码和密钥必须使用强密码
3. **限制资源**：为每个服务设置资源限制
4. **监控告警**：配置 Prometheus 告警规则
5. **日志收集**：确保日志正确收集到 ELK Stack
6. **定期备份**：配置自动备份策略
7. **安全扫描**：定期扫描镜像漏洞
8. **更新镜像**：定期更新基础镜像和应用版本

## 参考资源

- [Docker 官方文档](https://docs.docker.com/)
- [Docker Compose 文档](https://docs.docker.com/compose/)
- [Alpine Linux](https://alpinelinux.org/)
- [Spring Boot Docker 指南](https://spring.io/guides/gs/spring-boot-docker/)

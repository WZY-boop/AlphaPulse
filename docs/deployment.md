# 部署文档

## 前置要求

- Docker 20.10+
- Docker Compose 2.0+
- 至少 4GB 可用内存
- 至少 10GB 可用磁盘空间

## Docker Compose 部署（推荐）

### 1. 环境配置

复制环境变量模板：

```bash
cp env.example .env
```

编辑 `.env` 文件，根据需要修改配置（数据库密码、JWT密钥等）。

**重要安全提示**：
- 生产环境必须修改所有默认密码和密钥
- JWT_SECRET 应使用强随机密钥（至少32个字符），可使用 `openssl rand -base64 32` 生成
- 不要将 `.env` 文件提交到版本控制系统

### 2. 启动所有服务

```bash
# 构建并启动所有服务
docker-compose up -d --build

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

### 3. 验证服务

- **前端**: http://localhost:5173
- **Java 后端**: http://localhost:8080/actuator/health
- **Python 引擎**: http://localhost:8000/docs
- **MySQL**: localhost:3306
- **Redis**: localhost:6379

### 4. 停止服务

```bash
# 停止所有服务（保留数据）
docker-compose stop

# 停止并删除容器（保留数据卷）
docker-compose down

# 停止并删除所有（包括数据卷）
docker-compose down -v
```

### 5. 数据持久化

数据存储在 Docker volumes 中：

- `mysql_data`: MySQL 数据
- `redis_data`: Redis 数据
- `python_data`: Python 引擎的 Parquet 和 DuckDB 数据

查看 volumes：

```bash
docker volume ls
```

备份数据：

```bash
# 备份 MySQL
docker exec alphapulse-mysql mysqldump -u root -p alphapulse > backup.sql

# 备份 Python 数据
docker run --rm -v alphapulse_python_data:/data -v $(pwd):/backup alpine tar czf /backup/python_data_backup.tar.gz /data
```

## 手动部署

### Python 引擎

```bash
cd python-engine

# 安装依赖
poetry install

# 设置环境变量
export REDIS_HOST=localhost
export REDIS_PORT=6379

# 启动服务
poetry run uvicorn alphapulse.api.main:app --host 0.0.0.0 --port 8000
```

### Java 后端

```bash
cd java-backend

# 编译
mvn clean package -DskipTests

# 运行
java -jar target/alphapulse-backend-0.1.0.jar
```

### Vue 前端

```bash
cd vue-frontend

# 安装依赖
npm install

# 开发模式
npm run dev

# 生产构建
npm run build

# 预览构建结果
npm run preview
```

## 生产环境部署建议

### 1. 安全配置

- 修改默认密码（MySQL、Redis）
- 使用强 JWT 密钥（至少 256 位）
- 配置 HTTPS（使用 Nginx 反向代理）
- 限制数据库访问（仅允许应用服务器访问）

### 2. 性能优化

- 配置 MySQL 连接池大小
- 启用 Redis 持久化（AOF）
- 配置 Nginx 缓存静态资源
- 使用 CDN 加速前端资源

### 3. 监控和日志

- 配置日志聚合（ELK Stack）
- 设置监控告警（Prometheus + Grafana）
- 定期备份数据库

### 4. 高可用部署

- 使用负载均衡器（Nginx/HAProxy）
- 配置数据库主从复制
- 使用 Redis 哨兵模式
- 容器编排（Kubernetes）

## 故障排查

### 查看服务日志

```bash
# 查看所有服务日志
docker-compose logs

# 查看特定服务日志
docker-compose logs python-engine
docker-compose logs java-backend
docker-compose logs vue-frontend
```

### 检查服务健康状态

```bash
# 检查容器状态
docker-compose ps

# 检查健康检查
docker inspect alphapulse-python-engine | grep Health -A 10
```

### 常见问题

1. **端口冲突**: 修改 `.env` 文件中的端口配置
2. **数据库连接失败**: 检查 MySQL 容器是否正常运行
3. **Redis 连接失败**: 检查 Redis 容器是否正常运行
4. **前端无法访问后端**: 检查 Nginx 配置中的代理设置

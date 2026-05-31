# CI/CD 流水线配置指南

## 概述

本项目使用 GitHub Actions 实现持续集成（CI）和持续部署（CD）。CI 流水线在每次代码提交时自动运行，CD 流水线在推送到主分支时自动触发部署。

## CI 流水线

### 触发条件

- 推送到 `main` 或 `develop` 分支
- 创建 Pull Request 到 `main` 或 `develop` 分支

### 工作流步骤

#### 1. Python 代码质量检查

- **工具**: Ruff, Black, MyPy
- **检查项**:
  - 代码风格检查（Ruff）
  - 代码格式化检查（Black）
  - 类型检查（MyPy）

#### 2. Python 单元测试

- **工具**: pytest
- **覆盖率**: 使用 pytest-cov 生成覆盖率报告
- **报告**: 上传到 Codecov

#### 3. Java 代码质量检查

- **工具**: SpotBugs, Checkstyle
- **检查项**:
  - 静态代码分析（SpotBugs）
  - 代码风格检查（Checkstyle，使用 Google 代码规范）

#### 4. Java 构建和测试

- **服务依赖**: MySQL 8.0, Redis 7
- **步骤**:
  1. 运行 Flyway 数据库迁移
  2. Maven 构建
  3. 运行单元测试
  4. 上传测试结果和覆盖率报告

#### 5. API Gateway 构建和测试

- 构建和测试 API Gateway 服务
- 运行代码质量检查

#### 6. 前端构建

- **工具**: npm
- **步骤**:
  1. 安装依赖
  2. 运行 linter
  3. 构建生产版本
  4. 上传构建产物

#### 7. Docker 镜像构建

- 在所有测试通过后构建 Docker 镜像
- 使用 GitHub Actions 缓存优化构建速度
- 构建的镜像：
  - `alphapulse-python-engine:latest`
  - `alphapulse-java-backend:latest`
  - `alphapulse-api-gateway:latest`
  - `alphapulse-vue-frontend:latest`

## CD 流水线

### 触发条件

- 推送到 `main` 分支（自动触发）
- 手动触发（workflow_dispatch）

### 工作流步骤

#### 1. 构建和推送 Docker 镜像

- **镜像仓库**: GitHub Container Registry (ghcr.io)
- **镜像命名**: `ghcr.io/{owner}/alphapulse-{service-name}`
- **标签策略**:
  - `latest`: 主分支最新版本
  - `{branch}-{sha}`: 基于分支和提交 SHA
  - `{version}`: 语义化版本标签

#### 2. 部署到生产环境

- **环境**: production
- **步骤**:
  1. 发送部署开始通知
  2. 执行部署脚本（需要根据实际情况配置）
  3. 健康检查
  4. 发送部署结果通知

#### 3. 部署通知

支持多种通知方式：

- **Slack**: 通过 Slack Webhook 发送通知
- **钉钉**: 通过钉钉机器人发送通知
- **企业微信**: 通过企业微信 Webhook 发送通知

## 配置说明

### 必需的 GitHub Secrets

在 GitHub 仓库设置中添加以下 Secrets：

#### 通知配置（可选）

- `SLACK_WEBHOOK_URL`: Slack Webhook URL
- `DINGTALK_TOKEN`: 钉钉机器人 Token
- `DINGTALK_SECRET`: 钉钉机器人 Secret
- `WECHAT_WEBHOOK_URL`: 企业微信 Webhook URL

### 部署服务器配置

CD 流水线中的部署步骤需要根据实际情况配置：

1. **SSH 密钥**: 在 GitHub Secrets 中添加 `DEPLOY_SSH_KEY`
2. **服务器信息**: 配置服务器地址和路径
3. **部署脚本**: 更新 `.github/workflows/cd.yml` 中的部署命令

示例部署脚本：

```bash
# 在服务器上执行
cd /path/to/alphapulse
docker-compose pull
docker-compose up -d
docker-compose ps
```

### 健康检查配置

更新健康检查 URL 和检查逻辑：

```yaml
- name: Health check
  run: |
    sleep 30
    curl -f https://your-domain.com/health || exit 1
```

## 本地测试

### 运行 Python 代码质量检查

```bash
cd python-engine
poetry run ruff check .
poetry run black --check .
poetry run mypy src/alphapulse
```

### 运行 Python 测试

```bash
cd python-engine
poetry run pytest tests/ -v --cov=src/alphapulse --cov-report=xml
```

### 运行 Java 代码质量检查

```bash
cd java-backend
mvn checkstyle:check
mvn spotbugs:check
```

### 运行 Java 测试

```bash
cd java-backend
mvn clean test
```

### 构建 Docker 镜像

```bash
# Python Engine
docker build -f docker/python-engine/Dockerfile -t alphapulse-python-engine:latest .

# Java Backend
docker build -f docker/java-backend/Dockerfile -t alphapulse-java-backend:latest .

# API Gateway
docker build -f docker/api-gateway/Dockerfile -t alphapulse-api-gateway:latest .

# Vue Frontend
docker build -f docker/vue-frontend/Dockerfile -t alphapulse-vue-frontend:latest .
```

## 故障排查

### CI 失败

1. **检查日志**: 在 GitHub Actions 页面查看详细日志
2. **本地复现**: 在本地运行相同的命令
3. **依赖问题**: 检查依赖版本是否兼容
4. **测试失败**: 查看测试报告，修复失败的测试

### CD 失败

1. **镜像推送失败**: 检查 GitHub Token 权限
2. **部署失败**: 检查服务器连接和部署脚本
3. **健康检查失败**: 检查服务是否正常启动

### 通知未发送

1. **检查 Secrets**: 确认已正确配置通知相关的 Secrets
2. **检查 Webhook**: 验证 Webhook URL 是否有效
3. **查看日志**: 在 GitHub Actions 日志中查看通知发送情况

## 最佳实践

1. **分支策略**: 
   - `main`: 生产环境代码
   - `develop`: 开发环境代码
   - 功能分支: 从 `develop` 创建，合并回 `develop`

2. **提交信息**: 使用清晰的提交信息，便于追踪变更

3. **测试覆盖**: 确保新功能有对应的测试用例

4. **代码审查**: 所有代码变更需要通过 Pull Request 审查

5. **渐进式部署**: 考虑使用蓝绿部署或金丝雀部署策略

## 相关文档

- [GitHub Actions 文档](https://docs.github.com/en/actions)
- [Docker 部署指南](./docker-deployment.md)
- [测试指南](./testing-guide.md)

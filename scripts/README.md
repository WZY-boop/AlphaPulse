# 脚本使用说明

## 概述

本目录包含 AlphaPulse 系统的所有脚本，包括备份恢复脚本和测试运行脚本。

## 测试脚本

### 快速运行测试

我们提供了跨平台的测试运行脚本，可以快速运行测试并查看覆盖率报告。

#### Windows 用户

```bash
# 运行 Python 测试
scripts\run_tests.bat python

# 运行 Java 测试
scripts\run_tests.bat java

# 运行所有测试
scripts\run_tests.bat all
```

#### Linux/macOS 用户

```bash
# 添加执行权限（首次使用）
chmod +x scripts/run_tests.sh

# 运行 Python 测试
./scripts/run_tests.sh python

# 运行 Java 测试
./scripts/run_tests.sh java

# 运行所有测试
./scripts/run_tests.sh all
```

#### Python 脚本（跨平台）

```bash
# 运行 Python 测试
python scripts/run_tests.py python

# 运行 Java 测试
python scripts/run_tests.py java

# 运行所有测试
python scripts/run_tests.py all

# 打开覆盖率报告
python scripts/run_tests.py open-python
python scripts/run_tests.py open-java
```

#### 手动运行测试

**Python 引擎测试:**

```bash
cd python-engine
poetry run pytest
```

覆盖率报告位置:
- HTML: `python-engine/htmlcov/index.html`
- XML: `python-engine/coverage.xml`

**Java 后端测试:**

```bash
cd java-backend
mvn clean test jacoco:report jacoco:check
```

覆盖率报告位置:
- HTML: `java-backend/target/site/jacoco/index.html`
- XML: `java-backend/target/site/jacoco/jacoco.xml`

#### 覆盖率阈值

- **Python 引擎**: ≥ 80%
- **Java 后端**: ≥ 70%

如果覆盖率不达标，测试会失败并阻止提交。

详细文档请参考: [测试指南](../docs/TESTING-GUIDE.md)

---

## 备份脚本

## 概述

本目录包含 AlphaPulse 系统的所有备份和恢复脚本。

## 脚本列表

### 备份脚本

1. **backup_mysql.sh** - MySQL 数据库备份脚本
   - 使用 mysqldump 进行完整备份
   - 自动压缩备份文件
   - 生成备份元数据

2. **backup_parquet.sh** - Parquet 数据备份脚本
   - 备份 Parquet 文件和 DuckDB 数据库
   - 使用 tar + gzip 压缩
   - 生成备份元数据

3. **backup_all.sh** - 完整备份脚本
   - 同时执行 MySQL 和 Parquet 备份
   - 统一日志记录

### 恢复脚本

1. **restore_mysql.sh** - MySQL 数据库恢复脚本
   - 从备份文件恢复数据库
   - 支持压缩和未压缩备份

2. **restore_parquet.sh** - Parquet 数据恢复脚本
   - 从备份文件恢复 Parquet 数据

### 监控脚本

1. **backup_monitor.py** - 备份监控脚本
   - 检查备份状态
   - 提供 Prometheus 指标
   - 健康检查

## 使用方法

### 在 Docker 容器中执行

```bash
# MySQL 备份
docker exec alphapulse-backup-service /scripts/backup_mysql.sh

# Parquet 备份
docker exec alphapulse-backup-service /scripts/backup_parquet.sh

# 完整备份
docker exec alphapulse-backup-service /scripts/backup_all.sh

# MySQL 恢复
docker exec -it alphapulse-backup-service /scripts/restore_mysql.sh /backups/mysql/mysql_backup_20240101_020000.sql.gz

# Parquet 恢复
docker exec -it alphapulse-backup-service /scripts/restore_parquet.sh /backups/parquet/parquet_backup_20240101_020000.tar.gz
```

### 本地执行（需要 Docker 环境）

```bash
# 设置环境变量
export MYSQL_CONTAINER=alphapulse-mysql
export MYSQL_DATABASE=alphapulse
export MYSQL_USER=root
export MYSQL_PASSWORD=your_password
export DATA_VOLUME=alphapulse_python_data
export BACKUP_DIR=./backups

# 执行备份
bash scripts/backup_mysql.sh
bash scripts/backup_parquet.sh
bash scripts/backup_all.sh
```

## 环境变量

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `MYSQL_CONTAINER` | `alphapulse-mysql` | MySQL 容器名称 |
| `MYSQL_DATABASE` | `alphapulse` | 数据库名称 |
| `MYSQL_USER` | `root` | MySQL 用户名 |
| `MYSQL_PASSWORD` | `root` | MySQL 密码 |
| `DATA_VOLUME` | `alphapulse_python_data` | Parquet 数据卷名称 |
| `BACKUP_DIR` | `/backups` | 备份目录 |
| `RETENTION_DAYS` | `7` | 每日备份保留天数 |
| `RETENTION_WEEKS` | `4` | 周备份保留周数 |

## 备份文件格式

### MySQL 备份
- 文件名: `mysql_backup_YYYYMMDD_HHMMSS.sql.gz`
- 元数据: `mysql_backup_YYYYMMDD_HHMMSS.json`

### Parquet 备份
- 文件名: `parquet_backup_YYYYMMDD_HHMMSS.tar.gz`
- 元数据: `parquet_backup_YYYYMMDD_HHMMSS.json`

## 备份保留策略

- **每日备份**: 保留 7 天
- **周备份**: 保留 4 周（28 天）
- 自动清理过期备份

## 定时任务

备份服务使用 cron 定时执行：
- 每天凌晨 2:00 - 完整备份
- 每周日凌晨 3:00 - 周备份

## 监控和告警

备份监控服务提供 Prometheus 指标：
- 访问地址: `http://localhost:9091/metrics`
- 告警规则: 见 `docker/prometheus/alerts.yml`

## 故障排查

### 备份失败

1. 检查容器状态:
   ```bash
   docker ps | grep backup
   ```

2. 查看日志:
   ```bash
   docker logs alphapulse-backup-service
   ```

3. 检查磁盘空间:
   ```bash
   docker exec alphapulse-backup-service df -h /backups
   ```

### 恢复失败

1. 检查备份文件完整性:
   ```bash
   # MySQL
   gunzip -t /backups/mysql/mysql_backup_*.sql.gz
   
   # Parquet
   tar -tzf /backups/parquet/parquet_backup_*.tar.gz
   ```

2. 检查数据库连接:
   ```bash
   docker exec alphapulse-mysql mysqladmin ping -h localhost -u root -p
   ```

## 相关文档

- [备份策略文档](../docs/backup-strategy.md)
- [部署文档](../docs/deployment.md)

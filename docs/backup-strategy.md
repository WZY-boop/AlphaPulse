# 数据备份策略文档

## 概述

AlphaPulse 系统实现了完整的数据备份策略，包括 MySQL 数据库备份和 Parquet 文件备份，确保数据安全性和可恢复性。

## 备份组件

### 1. MySQL 数据库备份

**脚本**: `scripts/backup_mysql.sh`

**功能**:
- 使用 `mysqldump` 进行完整数据库备份
- 支持事务一致性备份（`--single-transaction`）
- 自动压缩备份文件（`.sql.gz`）
- 生成备份元数据（JSON 格式）

**备份位置**: `/backups/mysql/`

**备份文件命名**: `mysql_backup_YYYYMMDD_HHMMSS.sql.gz`

### 2. Parquet 文件备份

**脚本**: `scripts/backup_parquet.sh`

**功能**:
- 备份 Parquet 数据文件（按年月分区）
- 备份 DuckDB 数据库文件
- 使用 tar + gzip 压缩
- 生成备份元数据（JSON 格式）

**备份位置**: `/backups/parquet/`

**备份文件命名**: `parquet_backup_YYYYMMDD_HHMMSS.tar.gz`

### 3. 完整备份

**脚本**: `scripts/backup_all.sh`

**功能**:
- 同时执行 MySQL 和 Parquet 备份
- 统一日志记录
- 错误处理和状态报告

## 备份保留策略

### 每日备份
- **保留期**: 7 天
- **执行时间**: 每天凌晨 2:00
- **自动清理**: 超过 7 天的每日备份自动删除

### 每周备份
- **保留期**: 4 周（28 天）
- **执行时间**: 每周日凌晨 3:00
- **自动清理**: 超过 4 周的周备份自动删除

### 备份文件结构

```
/backups/
├── mysql/
│   ├── mysql_backup_20240101_020000.sql.gz
│   ├── mysql_backup_20240101_020000.json
│   ├── mysql_backup_weekly_20240107_030000.sql.gz
│   └── ...
├── parquet/
│   ├── parquet_backup_20240101_020000.tar.gz
│   ├── parquet_backup_20240101_020000.json
│   ├── parquet_backup_weekly_20240107_030000.tar.gz
│   └── ...
└── backup.log
```

## 定时任务配置

备份服务使用 cron 定时执行备份任务：

```cron
# 每天凌晨 2:00 执行完整备份
0 2 * * * /scripts/backup_all.sh

# 每周日凌晨 3:00 执行完整备份（周备份）
0 3 * * 0 /scripts/backup_all.sh
```

## 监控和告警

### Prometheus 指标

备份监控服务提供以下 Prometheus 指标：

- `backup_last_success_time{backup_type}`: 最后一次成功备份的时间戳
- `backup_last_failure_time{backup_type}`: 最后一次失败备份的时间戳
- `backup_duration_seconds{backup_type}`: 备份耗时（秒）
- `backup_size_bytes{backup_type}`: 备份文件大小（字节）
- `backup_status{backup_type}`: 备份状态（1=成功，0=失败）
- `backup_retention_days{backup_type}`: 备份保留天数

### 告警规则

#### 1. 备份失败告警
- **条件**: `backup_status == 0` 持续 5 分钟
- **严重程度**: Critical
- **描述**: MySQL 或 Parquet 备份失败

#### 2. 备份过期告警
- **条件**: 超过 36 小时未备份
- **严重程度**: Warning
- **描述**: 备份已过期，需要检查备份任务

## 数据恢复

### MySQL 恢复

**脚本**: `scripts/restore_mysql.sh`

**使用方法**:
```bash
# 恢复压缩备份
./scripts/restore_mysql.sh /backups/mysql/mysql_backup_20240101_020000.sql.gz

# 恢复未压缩备份
./scripts/restore_mysql.sh /backups/mysql/mysql_backup_20240101_020000.sql
```

**注意事项**:
- 恢复操作会覆盖当前数据库
- 执行前需要确认（输入 "yes"）
- 建议在恢复前先备份当前数据

### Parquet 恢复

**脚本**: `scripts/restore_parquet.sh`

**使用方法**:
```bash
./scripts/restore_parquet.sh /backups/parquet/parquet_backup_20240101_020000.tar.gz
```

**注意事项**:
- 恢复操作会覆盖当前 Parquet 数据
- 执行前需要确认（输入 "yes"）
- 数据卷不存在时会自动创建

## 手动备份

### 执行 MySQL 备份
```bash
docker exec alphapulse-backup-service /scripts/backup_mysql.sh
```

### 执行 Parquet 备份
```bash
docker exec alphapulse-backup-service /scripts/backup_parquet.sh
```

### 执行完整备份
```bash
docker exec alphapulse-backup-service /scripts/backup_all.sh
```

## 备份验证

### 检查备份状态
```bash
# 查看备份文件列表
docker exec alphapulse-backup-service ls -lh /backups/mysql/
docker exec alphapulse-backup-service ls -lh /backups/parquet/

# 查看备份日志
docker exec alphapulse-backup-service tail -f /var/log/backup/backup.log
```

### 查看备份元数据
```bash
# MySQL 备份元数据
docker exec alphapulse-backup-service cat /backups/mysql/mysql_backup_20240101_020000.json

# Parquet 备份元数据
docker exec alphapulse-backup-service cat /backups/parquet/parquet_backup_20240101_020000.json
```

### 查看监控指标
```bash
# 访问 Prometheus 指标端点
curl http://localhost:9091/metrics
```

## 配置说明

### 环境变量

备份服务支持以下环境变量配置：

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
| `METRICS_PORT` | `9091` | 监控指标端口 |

## 最佳实践

1. **定期验证备份**: 每月至少进行一次恢复测试
2. **监控备份状态**: 关注 Prometheus 告警，及时处理备份失败
3. **异地备份**: 考虑将备份文件同步到远程存储（S3、NFS 等）
4. **备份加密**: 生产环境建议对备份文件进行加密
5. **备份测试**: 定期测试恢复流程，确保备份可用

## 故障排查

### 备份失败

1. **检查容器状态**:
   ```bash
   docker ps | grep backup
   ```

2. **查看备份日志**:
   ```bash
   docker logs alphapulse-backup-service
   ```

3. **检查磁盘空间**:
   ```bash
   docker exec alphapulse-backup-service df -h /backups
   ```

4. **检查 MySQL 连接**:
   ```bash
   docker exec alphapulse-mysql mysqladmin ping -h localhost -u root -p
   ```

### 恢复失败

1. **检查备份文件完整性**:
   ```bash
   # MySQL 备份
   gunzip -t /backups/mysql/mysql_backup_*.sql.gz
   
   # Parquet 备份
   tar -tzf /backups/parquet/parquet_backup_*.tar.gz > /dev/null
   ```

2. **检查数据库连接**:
   ```bash
   docker exec alphapulse-mysql mysql -u root -p -e "SHOW DATABASES;"
   ```

3. **检查数据卷权限**:
   ```bash
   docker volume inspect alphapulse_python_data
   ```

## 扩展功能

### 远程备份（可选）

可以扩展备份脚本，支持将备份文件上传到远程存储：

- **AWS S3**: 使用 `aws s3 cp` 命令
- **NFS**: 挂载 NFS 卷到备份目录
- **FTP/SFTP**: 使用 `rsync` 或 `scp` 命令

### 增量备份（可选）

对于大型数据库，可以考虑实现增量备份：

- MySQL: 使用 `mysqlbinlog` 进行 binlog 备份
- Parquet: 只备份新增的分区文件

## 相关文档

- [部署文档](deployment.md)
- [架构文档](architecture.md)
- [监控和告警](TODO-PRIORITY-PLAN.md#p1-4-添加监控和告警)

#!/bin/bash
# 完整备份脚本
# 同时备份 MySQL 和 Parquet 数据

set -euo pipefail

# 配置变量
BACKUP_DIR="${BACKUP_DIR:-/backups}"
LOG_FILE="${LOG_FILE:-/backups/backup.log}"

# 日志函数
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $*" | tee -a "${LOG_FILE}"
}

log_error() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $*" | tee -a "${LOG_FILE}"
}

# 创建备份目录
mkdir -p "${BACKUP_DIR}/mysql"
mkdir -p "${BACKUP_DIR}/parquet"

log "========================================="
log "Starting full backup process"
log "========================================="

# 备份 MySQL
log "Step 1: Backing up MySQL database..."
if bash "$(dirname "$0")/backup_mysql.sh"; then
    log "MySQL backup: SUCCESS"
    MYSQL_STATUS=0
else
    log_error "MySQL backup: FAILED"
    MYSQL_STATUS=1
fi

# 备份 Parquet
log "Step 2: Backing up Parquet data..."
if bash "$(dirname "$0")/backup_parquet.sh"; then
    log "Parquet backup: SUCCESS"
    PARQUET_STATUS=0
else
    log_error "Parquet backup: FAILED"
    PARQUET_STATUS=1
fi

# 汇总结果
log "========================================="
if [ $MYSQL_STATUS -eq 0 ] && [ $PARQUET_STATUS -eq 0 ]; then
    log "Full backup completed successfully"
    exit 0
else
    log_error "Full backup completed with errors"
    exit 1
fi

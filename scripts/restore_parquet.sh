#!/bin/bash
# Parquet 文件恢复脚本
# 从备份文件恢复 Parquet 数据和 DuckDB 文件

set -euo pipefail

# 配置变量
DATA_VOLUME="${DATA_VOLUME:-alphapulse_python_data}"
BACKUP_DIR="${BACKUP_DIR:-/backups/parquet}"

# 日志函数
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $*" >&2
}

log_error() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $*" >&2
}

# 显示使用说明
usage() {
    cat <<EOF
Usage: $0 <backup_file>

Restore Parquet data from backup file.

Arguments:
  backup_file    Path to the backup file (.tar.gz)

Examples:
  $0 /backups/parquet/parquet_backup_20240101_120000.tar.gz

Environment variables:
  DATA_VOLUME     Data volume name (default: alphapulse_python_data)
  BACKUP_DIR      Backup directory (default: /backups/parquet)
EOF
    exit 1
}

# 检查参数
if [ $# -lt 1 ]; then
    log_error "Missing backup file argument"
    usage
fi

BACKUP_FILE="$1"

# 检查备份文件是否存在
if [ ! -f "${BACKUP_FILE}" ]; then
    log_error "Backup file not found: ${BACKUP_FILE}"
    exit 1
fi

# 检查数据卷是否存在
if ! docker volume inspect "${DATA_VOLUME}" >/dev/null 2>&1; then
    log_error "Data volume '${DATA_VOLUME}' does not exist"
    log "Creating data volume..."
    docker volume create "${DATA_VOLUME}" || {
        log_error "Failed to create data volume"
        exit 1
    }
fi

log "Starting Parquet data restore from: ${BACKUP_FILE}"

# 确认操作
read -p "This will overwrite the current data. Are you sure? (yes/no): " CONFIRM
if [ "${CONFIRM}" != "yes" ]; then
    log "Restore cancelled"
    exit 0
fi

# 创建临时容器来恢复数据
TEMP_CONTAINER="restore-temp-$(date +%s)"

log "Extracting backup to data volume..."

# 执行恢复
if docker run --rm \
    --name "${TEMP_CONTAINER}" \
    -v "${DATA_VOLUME}:/data" \
    -v "$(dirname "${BACKUP_FILE}"):/backup:ro" \
    alpine:latest \
    sh -c "
        # 清空现有数据（可选，保留原有结构）
        # rm -rf /data/parquet/* /data/duckdb/*
        
        # 解压备份文件
        cd /data
        tar xzf /backup/$(basename "${BACKUP_FILE}") || {
            echo 'ERROR: Failed to extract backup file' >&2
            exit 1
        }
        
        # 检查恢复是否成功
        if [ -d /data/parquet ] || [ -d /data/duckdb ]; then
            echo 'SUCCESS: Data restored'
            exit 0
        else
            echo 'ERROR: Restore verification failed' >&2
            exit 1
        fi
    "; then
    
    log "Parquet restore completed successfully"
    
    # 显示恢复的数据信息
    log "Verifying restored data..."
    docker run --rm \
        -v "${DATA_VOLUME}:/data:ro" \
        alpine:latest \
        sh -c "
            echo 'Parquet directory:'
            ls -lh /data/parquet 2>/dev/null || echo '  (empty)'
            echo ''
            echo 'DuckDB directory:'
            ls -lh /data/duckdb 2>/dev/null || echo '  (empty)'
        "
    
    exit 0
else
    log_error "Parquet restore failed"
    exit 1
fi

#!/bin/bash
# Parquet 文件备份脚本
# 备份 Python 引擎的 Parquet 数据和 DuckDB 文件

set -euo pipefail

# 配置变量
DATA_DIR="${DATA_DIR:-/data}"
BACKUP_DIR="${BACKUP_DIR:-/backups/parquet}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"
RETENTION_WEEKS="${RETENTION_WEEKS:-4}"

# 日志函数
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $*" >&2
}

log_error() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $*" >&2
}

# 创建备份目录
mkdir -p "${BACKUP_DIR}"

# 生成备份文件名（带时间戳）
TIMESTAMP=$(date +'%Y%m%d_%H%M%S')
BACKUP_FILE="${BACKUP_DIR}/parquet_backup_${TIMESTAMP}.tar.gz"
BACKUP_METADATA="${BACKUP_DIR}/parquet_backup_${TIMESTAMP}.json"

# 检查数据目录是否存在
if [ ! -d "${DATA_DIR}" ]; then
    log_error "Data directory '${DATA_DIR}' does not exist"
    exit 1
fi

log "Starting Parquet data backup from directory: ${DATA_DIR}"

# 执行备份：直接从挂载的数据目录打包，无需 docker.sock
if tar czf "${BACKUP_FILE}" -C "${DATA_DIR}" \
    parquet/ \
    duckdb/ \
    2>&1 | grep -v 'Removing leading' || true; then

    # 获取备份文件大小
    BACKUP_SIZE=$(du -h "${BACKUP_FILE}" | cut -f1)
    
    # 计算备份的数据大小
    DATA_SIZE=$(du -sh "${DATA_DIR}" 2>/dev/null | cut -f1 || echo "unknown")
    
    # 创建元数据文件（如果失败不影响备份成功状态）
    if cat > "${BACKUP_METADATA}" <<EOF
{
    "timestamp": "${TIMESTAMP}",
    "data_dir": "${DATA_DIR}",
    "backup_file": "$(basename "${BACKUP_FILE}")",
    "backup_size": "${BACKUP_SIZE}",
    "data_size": "${DATA_SIZE}",
    "backup_type": "full",
    "status": "success"
}
EOF
    then
        log "Backup metadata created: ${BACKUP_METADATA}"
    else
        log_error "Failed to create backup metadata file, but backup succeeded"
    fi
    
    log "Parquet backup completed successfully: ${BACKUP_FILE} (${BACKUP_SIZE}, data: ${DATA_SIZE})"
    
    # 清理旧备份（保留策略）
    log "Cleaning up old backups..."
    
    # 删除超过保留期的每日备份（保留 RETENTION_DAYS 天）
    find "${BACKUP_DIR}" -name "parquet_backup_*.tar.gz" -type f -mtime +${RETENTION_DAYS} -delete 2>/dev/null || true
    find "${BACKUP_DIR}" -name "parquet_backup_*.json" -type f -mtime +${RETENTION_DAYS} -delete 2>/dev/null || true
    
    # 保留每周备份（每周日的备份保留 RETENTION_WEEKS 周）
    DAY_OF_WEEK=$(date +%u)  # 1=Monday, 7=Sunday
    if [ "${DAY_OF_WEEK}" -eq 7 ]; then
        # 这是周备份，保留 RETENTION_WEEKS 周
        WEEK_BACKUP_RETENTION=$((RETENTION_WEEKS * 7))
        # 标记为周备份
        WEEK_BACKUP_FILE="${BACKUP_DIR}/parquet_backup_weekly_${TIMESTAMP}.tar.gz"
        cp "${BACKUP_FILE}" "${WEEK_BACKUP_FILE}"
        log "Weekly backup created: ${WEEK_BACKUP_FILE}"
        # 删除超过保留期的周备份
        find "${BACKUP_DIR}" -name "parquet_backup_weekly_*.tar.gz" -type f -mtime +${WEEK_BACKUP_RETENTION} -delete 2>/dev/null || true
    fi
    
    log "Backup cleanup completed"
    exit 0
else
    log_error "Parquet backup failed"
    
    # 创建失败元数据文件
    cat > "${BACKUP_METADATA}" <<EOF
{
    "timestamp": "${TIMESTAMP}",
    "data_dir": "${DATA_DIR}",
    "backup_file": "$(basename "${BACKUP_FILE}")",
    "backup_size": "0",
    "data_size": "unknown",
    "backup_type": "full",
    "status": "failure",
    "error": "Backup process failed"
}
EOF
    
    exit 1
fi

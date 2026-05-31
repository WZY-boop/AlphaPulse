#!/bin/bash
# MySQL 备份脚本
# 使用 mysqldump 备份 MySQL 数据库

set -euo pipefail

# 配置变量
MYSQL_HOST="${MYSQL_HOST:-mysql}"
MYSQL_PORT="${MYSQL_PORT:-3306}"
MYSQL_DATABASE="${MYSQL_DATABASE:-alphapulse}"
MYSQL_USER="${MYSQL_USER:?MYSQL_USER is required (e.g. set in env or docker-compose)}"
MYSQL_PASSWORD="${MYSQL_PASSWORD:?MYSQL_PASSWORD is required (e.g. set in env or docker-compose)}"
BACKUP_DIR="${BACKUP_DIR:-/backups/mysql}"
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
BACKUP_FILE="${BACKUP_DIR}/mysql_backup_${TIMESTAMP}.sql.gz"
BACKUP_METADATA="${BACKUP_DIR}/mysql_backup_${TIMESTAMP}.json"

# 检查 MySQL 是否可用
log "Checking MySQL connectivity on ${MYSQL_HOST}:${MYSQL_PORT} ..."
if ! mysqladmin ping \
    -h "${MYSQL_HOST}" \
    -P "${MYSQL_PORT}" \
    -u "${MYSQL_USER}" \
    -p"${MYSQL_PASSWORD}" >/dev/null 2>&1; then
    log_error "Unable to connect to MySQL at ${MYSQL_HOST}:${MYSQL_PORT} with provided credentials"
    exit 1
fi

log "Starting MySQL backup for database: ${MYSQL_DATABASE} on ${MYSQL_HOST}:${MYSQL_PORT}"

# 执行备份（直接通过网络连接到 MySQL，而不是依赖 docker.sock）
if mysqldump \
    -h "${MYSQL_HOST}" \
    -P "${MYSQL_PORT}" \
    -u "${MYSQL_USER}" \
    -p"${MYSQL_PASSWORD}" \
    --single-transaction \
    --routines \
    --triggers \
    --events \
    --quick \
    --lock-tables=false \
    "${MYSQL_DATABASE}" | gzip > "${BACKUP_FILE}"; then
    
    # 获取备份文件大小
    BACKUP_SIZE=$(du -h "${BACKUP_FILE}" | cut -f1)
    
    # 创建元数据文件（如果失败不影响备份成功状态）
    if cat > "${BACKUP_METADATA}" <<EOF
{
    "timestamp": "${TIMESTAMP}",
    "database": "${MYSQL_DATABASE}",
    "backup_file": "$(basename "${BACKUP_FILE}")",
    "backup_size": "${BACKUP_SIZE}",
    "backup_type": "full",
    "status": "success"
}
EOF
    then
        log "Backup metadata created: ${BACKUP_METADATA}"
    else
        log_error "Failed to create backup metadata file, but backup succeeded"
    fi
    
    log "MySQL backup completed successfully: ${BACKUP_FILE} (${BACKUP_SIZE})"
    
    # 清理旧备份（保留策略）
    log "Cleaning up old backups..."
    
    # 删除超过保留期的每日备份（保留 RETENTION_DAYS 天）
    find "${BACKUP_DIR}" -name "mysql_backup_*.sql.gz" -type f -mtime +${RETENTION_DAYS} -delete 2>/dev/null || true
    find "${BACKUP_DIR}" -name "mysql_backup_*.json" -type f -mtime +${RETENTION_DAYS} -delete 2>/dev/null || true
    
    # 保留每周备份（每周日的备份保留 RETENTION_WEEKS 周）
    # 每周日执行备份时，保留该备份 RETENTION_WEEKS 周
    DAY_OF_WEEK=$(date +%u)  # 1=Monday, 7=Sunday
    if [ "${DAY_OF_WEEK}" -eq 7 ]; then
        # 这是周备份，保留 RETENTION_WEEKS 周
        WEEK_BACKUP_RETENTION=$((RETENTION_WEEKS * 7))
        # 标记为周备份（通过创建符号链接或重命名）
        WEEK_BACKUP_FILE="${BACKUP_DIR}/mysql_backup_weekly_${TIMESTAMP}.sql.gz"
        cp "${BACKUP_FILE}" "${WEEK_BACKUP_FILE}"
        log "Weekly backup created: ${WEEK_BACKUP_FILE}"
        # 删除超过保留期的周备份
        find "${BACKUP_DIR}" -name "mysql_backup_weekly_*.sql.gz" -type f -mtime +${WEEK_BACKUP_RETENTION} -delete 2>/dev/null || true
    fi
    
    log "Backup cleanup completed"
    exit 0
else
    log_error "MySQL backup failed"
    
    # 创建失败元数据文件
    cat > "${BACKUP_METADATA}" <<EOF
{
    "timestamp": "${TIMESTAMP}",
    "database": "${MYSQL_DATABASE}",
    "backup_file": "$(basename "${BACKUP_FILE}")",
    "backup_size": "0",
    "backup_type": "full",
    "status": "failure",
    "error": "Backup process failed"
}
EOF
    
    exit 1
fi

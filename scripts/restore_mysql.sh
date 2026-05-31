#!/bin/bash
# MySQL 恢复脚本
# 从备份文件恢复 MySQL 数据库

set -euo pipefail

# 配置变量
MYSQL_CONTAINER="${MYSQL_CONTAINER:-alphapulse-mysql}"
MYSQL_DATABASE="${MYSQL_DATABASE:-alphapulse}"
MYSQL_USER="${MYSQL_USER:-root}"
MYSQL_PASSWORD="${MYSQL_PASSWORD:-root}"
BACKUP_DIR="${BACKUP_DIR:-/backups/mysql}"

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

Restore MySQL database from backup file.

Arguments:
  backup_file    Path to the backup file (.sql.gz or .sql)

Examples:
  $0 /backups/mysql/mysql_backup_20240101_120000.sql.gz
  $0 /backups/mysql/mysql_backup_20240101_120000.sql

Environment variables:
  MYSQL_CONTAINER    MySQL container name (default: alphapulse-mysql)
  MYSQL_DATABASE     Database name (default: alphapulse)
  MYSQL_USER         MySQL user (default: root)
  MYSQL_PASSWORD     MySQL password (default: root)
  BACKUP_DIR         Backup directory (default: /backups/mysql)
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

# 检查 MySQL 容器是否运行
if ! docker ps --format '{{.Names}}' | grep -q "^${MYSQL_CONTAINER}$"; then
    log_error "MySQL container '${MYSQL_CONTAINER}' is not running"
    exit 1
fi

log "Starting MySQL restore from: ${BACKUP_FILE}"

# 确认操作
read -p "This will overwrite the current database. Are you sure? (yes/no): " CONFIRM
if [ "${CONFIRM}" != "yes" ]; then
    log "Restore cancelled"
    exit 0
fi

# 判断备份文件类型并恢复
if [[ "${BACKUP_FILE}" == *.gz ]]; then
    # 压缩文件，使用 gunzip 解压后恢复
    log "Decompressing and restoring from compressed backup..."
    if gunzip -c "${BACKUP_FILE}" | docker exec -i "${MYSQL_CONTAINER}" \
        mysql -u "${MYSQL_USER}" -p"${MYSQL_PASSWORD}" "${MYSQL_DATABASE}"; then
        log "MySQL restore completed successfully"
        exit 0
    else
        log_error "MySQL restore failed"
        exit 1
    fi
else
    # 未压缩文件，直接恢复
    log "Restoring from uncompressed backup..."
    if docker exec -i "${MYSQL_CONTAINER}" \
        mysql -u "${MYSQL_USER}" -p"${MYSQL_PASSWORD}" "${MYSQL_DATABASE}" < "${BACKUP_FILE}"; then
        log "MySQL restore completed successfully"
        exit 0
    else
        log_error "MySQL restore failed"
        exit 1
    fi
fi

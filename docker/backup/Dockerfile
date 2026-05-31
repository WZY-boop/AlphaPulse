FROM alpine:latest

# 安装必要的工具
RUN apk add --no-cache \
    bash \
    mysql-client \
    gzip \
    tar \
    curl \
    wget \
    python3 \
    py3-pip \
    dcron

# 安装 Python 依赖
RUN pip3 install --no-cache-dir prometheus-client

# 创建备份目录
RUN mkdir -p /backups/mysql /backups/parquet /var/log/backup

# 复制备份脚本
COPY scripts/ /scripts/
RUN chmod +x /scripts/*.sh

# 复制监控脚本
COPY scripts/backup_monitor.py /scripts/backup_monitor.py
RUN chmod +x /scripts/backup_monitor.py

# 复制 cron 配置
COPY docker/backup/crontab /etc/cron.d/backup
RUN chmod 0644 /etc/cron.d/backup && \
    crontab /etc/cron.d/backup

# 创建启动脚本
RUN echo '#!/bin/sh' > /entrypoint.sh && \
    echo 'echo "Starting backup service..."' >> /entrypoint.sh && \
    echo 'crond -f -l 2 &' >> /entrypoint.sh && \
    echo 'python3 /scripts/backup_monitor.py &' >> /entrypoint.sh && \
    echo 'wait' >> /entrypoint.sh && \
    chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]

#!/usr/bin/env python3
"""
备份监控脚本
检查备份状态并发送 Prometheus 指标
"""

import os
import json
import time
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from prometheus_client import Gauge, Counter, start_http_server

# Prometheus 指标
backup_last_success_time = Gauge(
    'backup_last_success_time',
    'Timestamp of last successful backup',
    ['backup_type']
)

backup_last_failure_time = Gauge(
    'backup_last_failure_time',
    'Timestamp of last failed backup',
    ['backup_type']
)

backup_duration_seconds = Gauge(
    'backup_duration_seconds',
    'Duration of backup in seconds',
    ['backup_type']
)

backup_size_bytes = Gauge(
    'backup_size_bytes',
    'Size of backup in bytes',
    ['backup_type']
)

backup_status = Gauge(
    'backup_status',
    'Backup status (1=success, 0=failure)',
    ['backup_type']
)

backup_retention_days = Gauge(
    'backup_retention_days',
    'Number of days backups are retained',
    ['backup_type']
)

backup_count_total = Counter(
    'backup_count_total',
    'Total number of backups',
    ['backup_type', 'status']
)


class BackupMonitor:
    """备份监控器"""
    
    def __init__(self, backup_dir: str = "/backups"):
        self.backup_dir = Path(backup_dir)
        self.mysql_backup_dir = self.backup_dir / "mysql"
        self.parquet_backup_dir = self.backup_dir / "parquet"
    
    def find_latest_backup(self, backup_dir: Path, pattern: str) -> Optional[Path]:
        """查找最新的备份文件"""
        if not backup_dir.exists():
            return None
        
        backups = list(backup_dir.glob(pattern))
        if not backups:
            return None
        
        # 按修改时间排序，返回最新的
        return max(backups, key=lambda p: p.stat().st_mtime)
    
    def parse_backup_metadata(self, metadata_file: Path) -> Optional[Dict]:
        """解析备份元数据"""
        if not metadata_file.exists():
            return None
        
        try:
            with open(metadata_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return None
    
    def check_mysql_backup(self) -> Dict:
        """检查 MySQL 备份状态"""
        latest_backup = self.find_latest_backup(
            self.mysql_backup_dir,
            "mysql_backup_*.sql.gz"
        )
        
        if not latest_backup:
            return {
                'status': 'no_backup',
                'last_backup_time': None,
                'last_failure_time': None,
                'backup_size': 0,
                'age_hours': None
            }
        
        # 查找对应的元数据文件
        metadata_file = latest_backup.parent / latest_backup.name.replace('.sql.gz', '.json')
        metadata = self.parse_backup_metadata(metadata_file)
        
        backup_time = datetime.fromtimestamp(latest_backup.stat().st_mtime)
        age_hours = (datetime.now() - backup_time).total_seconds() / 3600
        backup_status = 'success' if metadata and metadata.get('status') == 'success' else 'unknown'
        
        # 查找最近的失败备份
        last_failure_time = None
        if self.mysql_backup_dir.exists():
            for backup_file in sorted(self.mysql_backup_dir.glob("mysql_backup_*.sql.gz"), 
                                     key=lambda p: p.stat().st_mtime, reverse=True):
                metadata_file = backup_file.parent / backup_file.name.replace('.sql.gz', '.json')
                metadata = self.parse_backup_metadata(metadata_file)
                if metadata and metadata.get('status') == 'failure':
                    last_failure_time = datetime.fromtimestamp(backup_file.stat().st_mtime)
                    break
        
        return {
            'status': backup_status,
            'last_backup_time': backup_time,
            'last_failure_time': last_failure_time,
            'backup_size': latest_backup.stat().st_size,
            'age_hours': age_hours,
            'metadata': metadata
        }
    
    def check_parquet_backup(self) -> Dict:
        """检查 Parquet 备份状态"""
        latest_backup = self.find_latest_backup(
            self.parquet_backup_dir,
            "parquet_backup_*.tar.gz"
        )
        
        if not latest_backup:
            return {
                'status': 'no_backup',
                'last_backup_time': None,
                'last_failure_time': None,
                'backup_size': 0,
                'age_hours': None
            }
        
        # 查找对应的元数据文件
        metadata_file = latest_backup.parent / latest_backup.name.replace('.tar.gz', '.json')
        metadata = self.parse_backup_metadata(metadata_file)
        
        backup_time = datetime.fromtimestamp(latest_backup.stat().st_mtime)
        age_hours = (datetime.now() - backup_time).total_seconds() / 3600
        backup_status = 'success' if metadata and metadata.get('status') == 'success' else 'unknown'
        
        # 查找最近的失败备份
        last_failure_time = None
        if self.parquet_backup_dir.exists():
            for backup_file in sorted(self.parquet_backup_dir.glob("parquet_backup_*.tar.gz"), 
                                     key=lambda p: p.stat().st_mtime, reverse=True):
                metadata_file = backup_file.parent / backup_file.name.replace('.tar.gz', '.json')
                metadata = self.parse_backup_metadata(metadata_file)
                if metadata and metadata.get('status') == 'failure':
                    last_failure_time = datetime.fromtimestamp(backup_file.stat().st_mtime)
                    break
        
        return {
            'status': backup_status,
            'last_backup_time': backup_time,
            'last_failure_time': last_failure_time,
            'backup_size': latest_backup.stat().st_size,
            'age_hours': age_hours,
            'metadata': metadata
        }
    
    def count_backups(self, backup_dir: Path, pattern: str) -> Dict[str, int]:
        """统计备份文件数量（成功和失败）"""
        if not backup_dir.exists():
            return {'success': 0, 'failure': 0, 'total': 0}
        
        success_count = 0
        failure_count = 0
        
        for backup_file in backup_dir.glob(pattern):
            metadata_file = backup_file.parent / backup_file.name.replace('.sql.gz', '.json').replace('.tar.gz', '.json')
            metadata = self.parse_backup_metadata(metadata_file)
            if metadata:
                if metadata.get('status') == 'success':
                    success_count += 1
                elif metadata.get('status') == 'failure':
                    failure_count += 1
        
        return {
            'success': success_count,
            'failure': failure_count,
            'total': success_count + failure_count
        }
    
    def update_metrics(self):
        """更新 Prometheus 指标"""
        # MySQL 备份指标
        mysql_status = self.check_mysql_backup()
        if mysql_status['last_backup_time']:
            backup_last_success_time.labels(backup_type='mysql').set(
                mysql_status['last_backup_time'].timestamp()
            )
            backup_size_bytes.labels(backup_type='mysql').set(
                mysql_status['backup_size']
            )
            backup_status.labels(backup_type='mysql').set(
                1 if mysql_status['status'] == 'success' else 0
            )
        else:
            backup_status.labels(backup_type='mysql').set(0)
        
        # 记录失败备份时间
        if mysql_status['last_failure_time']:
            backup_last_failure_time.labels(backup_type='mysql').set(
                mysql_status['last_failure_time'].timestamp()
            )
        else:
            backup_last_failure_time.labels(backup_type='mysql').set(0)
        
        # 统计备份数量（注意：Counter指标是累积的，这里只记录当前状态）
        # 实际使用中，Counter应该在备份成功/失败时立即调用inc()，而不是在这里统计
        # 这里保留接口以便未来扩展
        
        # Parquet 备份指标
        parquet_status = self.check_parquet_backup()
        if parquet_status['last_backup_time']:
            backup_last_success_time.labels(backup_type='parquet').set(
                parquet_status['last_backup_time'].timestamp()
            )
            backup_size_bytes.labels(backup_type='parquet').set(
                parquet_status['backup_size']
            )
            backup_status.labels(backup_type='parquet').set(
                1 if parquet_status['status'] == 'success' else 0
            )
        else:
            backup_status.labels(backup_type='parquet').set(0)
        
        # 记录失败备份时间
        if parquet_status['last_failure_time']:
            backup_last_failure_time.labels(backup_type='parquet').set(
                parquet_status['last_failure_time'].timestamp()
            )
        else:
            backup_last_failure_time.labels(backup_type='parquet').set(0)
        
        # 统计备份数量（注意：Counter指标是累积的，这里只记录当前状态）
        # 实际使用中，Counter应该在备份成功/失败时立即调用inc()，而不是在这里统计
        # 这里保留接口以便未来扩展
    
    def check_backup_health(self) -> Dict:
        """检查备份健康状态"""
        mysql_status = self.check_mysql_backup()
        parquet_status = self.check_parquet_backup()
        
        # 检查备份是否过期（超过 25 小时未备份视为异常）
        mysql_healthy = (
            mysql_status['last_backup_time'] and
            mysql_status['age_hours'] and
            mysql_status['age_hours'] < 25 and
            mysql_status['status'] == 'success'
        )
        
        parquet_healthy = (
            parquet_status['last_backup_time'] and
            parquet_status['age_hours'] and
            parquet_status['age_hours'] < 25 and
            parquet_status['status'] == 'success'
        )
        
        return {
            'mysql': {
                'healthy': mysql_healthy,
                'status': mysql_status
            },
            'parquet': {
                'healthy': parquet_healthy,
                'status': parquet_status
            },
            'overall_healthy': mysql_healthy and parquet_healthy
        }


def main():
    """主函数"""
    monitor = BackupMonitor()
    
    # 启动 Prometheus HTTP 服务器
    port = int(os.getenv('METRICS_PORT', '9091'))
    start_http_server(port)
    print(f"Backup metrics server started on port {port}")
    
    # 定期更新指标
    while True:
        try:
            monitor.update_metrics()
            health = monitor.check_backup_health()
            
            if not health['overall_healthy']:
                print(f"WARNING: Backup health check failed")
                if not health['mysql']['healthy']:
                    print(f"  MySQL backup: {health['mysql']['status']}")
                if not health['parquet']['healthy']:
                    print(f"  Parquet backup: {health['parquet']['status']}")
            
            time.sleep(60)  # 每分钟更新一次
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error updating metrics: {e}")
            time.sleep(60)


if __name__ == '__main__':
    main()

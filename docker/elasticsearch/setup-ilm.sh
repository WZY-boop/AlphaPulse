#!/bin/bash
# Elasticsearch索引生命周期策略设置脚本

# 等待Elasticsearch启动
until curl -f http://localhost:9200/_cluster/health; do
  echo "Waiting for Elasticsearch to start..."
  sleep 5
done

# 创建索引生命周期策略
curl -X PUT "localhost:9200/_ilm/policy/alphapulse-logs-policy" \
  -H 'Content-Type: application/json' \
  -d @/usr/share/elasticsearch/config/ilm-policy.json

echo "Index lifecycle policy created successfully"

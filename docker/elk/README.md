# ELK Stack 日志收集系统

## 概述

本系统使用ELK Stack（Elasticsearch + Logstash + Kibana）实现集中式日志收集和分析。

## 架构

```
Java Backend ──TCP:5000──> Logstash ──> Elasticsearch
Python Engine ──TCP:5001──> Logstash ──> Elasticsearch ──> Kibana
```

## 服务端口

- **Elasticsearch**: 9200 (HTTP), 9300 (Transport)
- **Logstash**: 5000 (Java Backend TCP), 5001 (Python Engine TCP), 5002 (UDP)
- **Kibana**: 5601 (Web UI)

## 日志保留策略

- **保留期限**: 30天
- **索引策略**: 按日期自动创建索引（alphapulse-logs-YYYY.MM.dd）
- **生命周期管理**: 
  - Hot阶段：0-7天，高优先级
  - Warm阶段：7-30天，降低副本数
  - Delete阶段：30天后自动删除

## 配置说明

### Elasticsearch

- 配置文件：`docker/elasticsearch/elasticsearch.yml`
- 单节点模式（开发环境）
- 禁用安全认证（生产环境需要启用）

### Logstash

- 管道配置：`docker/logstash/pipeline/alphapulse.conf`
- 接收Java后端日志（TCP 5000）
- 接收Python引擎日志（TCP 5001）
- 自动解析JSON格式日志
- 提取HTTP请求信息、异常信息等

### Kibana

- 配置文件：`docker/kibana/kibana.yml`
- 自动连接Elasticsearch
- 支持中文界面

## 使用指南

### 1. 启动ELK Stack

```bash
docker-compose up -d elasticsearch logstash kibana
```

### 2. 访问Kibana

1. 打开浏览器访问 http://localhost:5601
2. 首次访问需要创建索引模式：
   - 进入 "Stack Management" > "Index Patterns"
   - 输入索引模式：`alphapulse-logs-*`
   - 选择时间字段：`@timestamp`

### 3. 查看日志

- **Discover**: 实时查看和搜索日志
- **Dashboard**: 查看预配置的仪表板
- **Dev Tools**: 使用Kibana查询语言（KQL）查询日志

### 4. 常用查询示例

```kql
# 查看所有错误日志
level: ERROR

# 查看Java后端日志
service_name: alphapulse-backend

# 查看特定请求的日志
requestId: "abc123"

# 查看包含异常的日志
has_exception: true

# 时间范围查询
@timestamp >= now()-1h

# 组合查询
level: ERROR AND service_name: alphapulse-backend
```

## 环境变量

在 `docker-compose.yml` 中可以配置以下环境变量：

- `ELASTICSEARCH_PORT`: Elasticsearch HTTP端口（默认：9200）
- `KIBANA_PORT`: Kibana Web端口（默认：5601）
- `LOGSTASH_TCP_PORT`: Logstash TCP端口（默认：5000）
- `LOGSTASH_TCP_PORT_PYTHON`: Python日志TCP端口（默认：5001）
- `ENVIRONMENT`: 环境名称（默认：production）

## 故障排查

### Elasticsearch无法启动

1. 检查内存是否足够（至少512MB）
2. 检查端口是否被占用
3. 查看日志：`docker logs alphapulse-elasticsearch`

### Logstash无法接收日志

1. 检查端口是否正确映射
2. 检查网络连接：`docker network inspect alphapulse-network`
3. 查看日志：`docker logs alphapulse-logstash`

### 日志未出现在Kibana

1. 确认索引已创建：访问 http://localhost:9200/_cat/indices
2. 检查索引模式是否正确配置
3. 确认时间范围选择正确

## 性能优化

### 生产环境建议

1. **Elasticsearch**:
   - 增加堆内存（-Xms2g -Xmx2g）
   - 配置多个节点
   - 启用安全认证

2. **Logstash**:
   - 增加工作线程数
   - 使用批量处理
   - 配置持久化队列

3. **索引优化**:
   - 根据日志量调整分片数
   - 配置合适的刷新间隔
   - 使用索引模板优化字段映射

## 监控

可以通过以下方式监控ELK Stack：

- Elasticsearch健康状态：http://localhost:9200/_cluster/health
- Logstash状态：http://localhost:9600/_node/stats
- Kibana状态：http://localhost:5601/api/status

# ELK Stack 快速开始指南

## 快速启动

1. **启动所有服务**（包括ELK Stack）：
   ```bash
   docker-compose up -d
   ```

2. **等待服务启动**（约1-2分钟）：
   ```bash
   # 检查Elasticsearch
   docker logs -f alphapulse-elasticsearch
   
   # 检查Logstash
   docker logs -f alphapulse-logstash
   
   # 检查Kibana
   docker logs -f alphapulse-kibana
   ```

3. **访问Kibana**：
   - 打开浏览器访问：http://localhost:5601
   - 首次访问需要等待Kibana完全启动（约30-60秒）

## 首次配置

### 1. 创建索引模式

1. 进入 "Stack Management" > "Index Patterns"
2. 点击 "Create index pattern"
3. 输入索引模式：`alphapulse-logs-*`
4. 点击 "Next step"
5. 选择时间字段：`@timestamp`
6. 点击 "Create index pattern"

### 2. 查看日志

1. 进入 "Discover"
2. 选择索引模式：`alphapulse-logs-*`
3. 查看实时日志

## 验证日志收集

### 检查Java后端日志

1. 在Kibana Discover中搜索：
   ```
   service_name: alphapulse-backend
   ```

2. 或者通过API检查：
   ```bash
   curl http://localhost:9200/alphapulse-logs-*/_search?q=service_name:alphapulse-backend
   ```

### 检查Python引擎日志

1. 在Kibana Discover中搜索：
   ```
   service_name: alphapulse-engine
   ```

2. 或者通过API检查：
   ```bash
   curl http://localhost:9200/alphapulse-logs-*/_search?q=service_name:alphapulse-engine
   ```

## 常用操作

### 查看错误日志

在Kibana Discover中使用查询：
```
level: ERROR
```

### 按服务过滤

```
service_name: alphapulse-backend
```

### 按时间范围过滤

在Kibana界面右上角选择时间范围，或使用查询：
```
@timestamp >= now()-1h
```

### 追踪请求

```
requestId: "your-request-id"
```

## 故障排查

### 服务无法启动

```bash
# 检查服务状态
docker-compose ps

# 查看服务日志
docker logs alphapulse-elasticsearch
docker logs alphapulse-logstash
docker logs alphapulse-kibana
```

### 日志未出现

1. **检查服务连接**：
   ```bash
   # 检查Java后端是否连接到Logstash
   docker logs alphapulse-java-backend | grep -i logstash
   
   # 检查Python引擎是否连接到Logstash
   docker logs alphapulse-python-engine | grep -i logstash
   ```

2. **检查Logstash是否接收日志**：
   ```bash
   docker logs alphapulse-logstash | tail -50
   ```

3. **检查Elasticsearch索引**：
   ```bash
   curl http://localhost:9200/_cat/indices/alphapulse-logs-*
   ```

### 性能问题

如果系统运行缓慢：

1. **增加Elasticsearch内存**：
   编辑 `docker-compose.yml`，修改：
   ```yaml
   - "ES_JAVA_OPTS=-Xms1g -Xmx1g"
   ```

2. **检查磁盘空间**：
   ```bash
   docker system df
   ```

## 下一步

- 创建自定义Kibana仪表板
- 配置告警规则
- 优化日志格式
- 设置日志保留策略

更多信息请参考 `README.md`。

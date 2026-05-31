# Kibana仪表板配置说明

## 自动配置的仪表板

Kibana会在启动时自动加载配置在 `provisioning/dashboards/` 目录下的仪表板。

## 手动创建仪表板

如果自动配置的仪表板不满足需求，可以在Kibana界面手动创建：

1. 访问 http://localhost:5601
2. 进入 "Stack Management" > "Index Patterns"
3. 创建索引模式：`alphapulse-logs-*`
4. 选择时间字段：`@timestamp`
5. 进入 "Discover" 查看日志
6. 进入 "Dashboard" 创建自定义仪表板

## 推荐的仪表板组件

### 1. 日志级别统计
- 类型：饼图
- 指标：按 `level` 字段分组统计

### 2. 服务日志趋势
- 类型：时间序列图
- X轴：`@timestamp`
- Y轴：日志数量
- 分组：`service_name`

### 3. 错误日志列表
- 类型：数据表
- 过滤：`level: ERROR`
- 显示字段：timestamp, service_name, message, exception

### 4. 请求追踪
- 类型：数据表
- 过滤：`requestId: *`
- 显示字段：requestId, service_name, message, timestamp

### 5. HTTP请求统计
- 类型：柱状图
- 指标：按 `http_method` 和 `http_uri` 分组统计

### 6. 异常堆栈分析
- 类型：词云或标签云
- 指标：从 `exception` 字段提取关键词

## 保存的搜索

可以创建以下常用搜索并保存：

1. **所有错误日志**
   ```
   level: ERROR
   ```

2. **Java后端日志**
   ```
   service_name: alphapulse-backend
   ```

3. **Python引擎日志**
   ```
   service_name: alphapulse-engine
   ```

4. **包含异常的日志**
   ```
   has_exception: true
   ```

5. **特定请求ID的日志**
   ```
   requestId: "your-request-id"
   ```

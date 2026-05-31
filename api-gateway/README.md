# AlphaPulse API Gateway

API网关服务，基于Spring Cloud Gateway实现，提供统一API入口、认证、限流等功能。

## 功能特性

- **统一API入口**: 所有API请求通过网关统一入口
- **JWT认证**: 统一验证JWT Token，保护需要认证的API
- **限流保护**: 基于Redis的令牌桶算法，防止API被滥用
- **请求日志**: 记录所有API请求和响应信息
- **负载均衡**: 通过Consul服务发现实现负载均衡
- **CORS支持**: 配置跨域资源共享

## 技术栈

- Spring Cloud Gateway 2023.0.0
- Spring Cloud Consul Discovery
- Spring Cloud LoadBalancer
- JWT (jjwt 0.12.3)
- Bucket4j (限流)
- Redis (限流存储)
- Micrometer (监控指标)
- Logback (日志)

## 配置说明

### 路由配置

- **Java后端路由**: `/api/**` -> `alphapulse-backend`
- **Python引擎路由**: `/api/v1/**` -> `quant-engine`
- **公开端点**: `/api/users/register`, `/api/users/login` (不需要认证)

### 限流配置

- Java后端: 100请求/秒，突发容量200
- Python引擎: 50请求/秒，突发容量100

### 认证配置

- 公开端点（注册、登录）不需要认证
- 其他所有API都需要JWT Token认证
- Token通过`Authorization: Bearer <token>`头传递

## 运行方式

### 本地运行

```bash
mvn spring-boot:run
```

### Docker运行

```bash
docker-compose up api-gateway
```

## 端口

- 默认端口: 8081
- 健康检查: http://localhost:8081/actuator/health
- Prometheus指标: http://localhost:8081/actuator/prometheus

## 环境变量

- `CONSUL_HOST`: Consul主机地址 (默认: consul)
- `CONSUL_PORT`: Consul端口 (默认: 8500)
- `SPRING_DATA_REDIS_HOST`: Redis主机 (默认: localhost)
- `SPRING_DATA_REDIS_PORT`: Redis端口 (默认: 6379)
- `JWT_SECRET`: JWT密钥
- `JWT_EXPIRATION`: JWT过期时间（毫秒，默认: 86400000）
- `LOGSTASH_HOST`: Logstash主机 (默认: localhost)
- `LOGSTASH_PORT`: Logstash端口 (默认: 5000)

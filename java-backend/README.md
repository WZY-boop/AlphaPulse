# Java 业务中台层

## 概述

Java 业务中台层基于 Spring Boot，提供用户管理、账户管理、策略配置等核心业务功能。

## 技术栈

- Spring Boot 3.x
- Spring Data JPA
- MySQL
- Redis
- Flyway (数据库迁移)
- Feign Client (调用 Python 引擎)

## 快速开始

```bash
# 编译项目
mvn clean install

# 运行应用
mvn spring-boot:run

# 数据库迁移
mvn flyway:migrate
```

## 运行测试

运行全部测试：

```bash
mvn test
```

运行 JWT 认证相关测试（说明见 `../docs/jwt-testing-guide.md`）：

```bash
mvn test -Dtest=JwtTokenProviderTest
mvn test -Dtest=JwtAuthenticationFilterTest
```

运行输入验证 / XSS 回归测试（示例）：

```bash
mvn test -Dtest=StrategyControllerTest
```

## API 文档

启动后访问：http://localhost:8080/swagger-ui.html

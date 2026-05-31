# JWT 认证测试指南

> **创建时间**: 2025年1月  
> **版本**: 1.0  
> **适用范围**: AlphaPulse Java Backend

---

## 📋 目录

1. [概述](#概述)
2. [测试文件结构](#测试文件结构)
3. [运行测试](#运行测试)
4. [测试用例说明](#测试用例说明)
5. [测试最佳实践](#测试最佳实践)
6. [常见问题](#常见问题)

---

## 概述

本文档描述了 AlphaPulse 项目中 JWT（JSON Web Token）认证机制的测试用例和测试指南。JWT 认证是系统的核心安全组件，确保所有 API 请求都经过适当的身份验证和授权。

### 测试覆盖范围

- ✅ JWT Token 生成和验证
- ✅ Token 解析和 Claims 提取
- ✅ Token 过期处理
- ✅ 认证过滤器行为
- ✅ 错误处理和异常场景
- ✅ 其他安全回归测试（输入验证 / XSS / SQL 注入防护，见文末附录）

---

## 测试文件结构

```
java-backend/src/test/java/com/alphapulse/common/security/
├── JwtTokenProviderTest.java          # JWT Token 提供者测试
└── JwtAuthenticationFilterTest.java   # JWT 认证过滤器测试
```

---

## 运行测试

### 使用 Maven 运行所有测试

```bash
cd java-backend
mvn test
```

### 运行特定测试类

```bash
# 运行 JwtTokenProviderTest
mvn test -Dtest=JwtTokenProviderTest

# 运行 JwtAuthenticationFilterTest
mvn test -Dtest=JwtAuthenticationFilterTest

# 运行所有安全相关测试
mvn test -Dtest=*Security*Test
```

### 使用 IDE 运行

在 IntelliJ IDEA 或 Eclipse 中：
1. 右键点击测试类文件
2. 选择 "Run Tests"
3. 查看测试结果和覆盖率报告

---

## 测试用例说明

### JwtTokenProviderTest

测试 `JwtTokenProvider` 类的所有功能，包括：

#### 1. Token 生成测试

- **shouldGenerateTokenWithUserDetails**: 测试使用 `UserDetails` 对象生成 Token
- **shouldGenerateTokenWithUsernameAndUserId**: 测试使用用户名和用户ID生成 Token

**示例**:
```java
String token = jwtTokenProvider.generateToken("testuser", 1L);
assertNotNull(token);
```

#### 2. Token 解析测试

- **shouldExtractUsernameFromToken**: 从 Token 中提取用户名
- **shouldExtractUserIdFromToken**: 从 Token 中提取用户ID
- **shouldExtractExpirationDateFromToken**: 从 Token 中提取过期时间

**示例**:
```java
String username = jwtTokenProvider.getUsernameFromToken(token);
Long userId = jwtTokenProvider.getUserIdFromToken(token);
```

#### 3. Token 验证测试

- **shouldValidateValidToken**: 验证有效 Token
- **shouldValidateTokenWithUserDetails**: 验证 Token 与 UserDetails 匹配
- **shouldRejectInvalidToken**: 拒绝无效 Token
- **shouldRejectTokenWithWrongSecret**: 拒绝使用错误密钥签名的 Token
- **shouldRejectExpiredToken**: 拒绝过期 Token

**示例**:
```java
Boolean isValid = jwtTokenProvider.validateToken(token);
assertTrue(isValid);
```

#### 4. 过期检测测试

- **shouldDetectExpiredToken**: 检测过期 Token
- **shouldDetectNonExpiredToken**: 检测未过期 Token

**示例**:
```java
Boolean isExpired = jwtTokenProvider.isTokenExpired(token);
assertTrue(isExpired);
```

### JwtAuthenticationFilterTest

测试 `JwtAuthenticationFilter` 过滤器的行为，包括：

#### 1. Token 提取测试

- **shouldExtractValidJwtTokenFromHeader**: 从请求头中提取有效 Token
- **shouldIgnoreRequestWithoutAuthorizationHeader**: 忽略没有 Authorization 头的请求
- **shouldIgnoreTokenWithoutBearerPrefix**: 忽略没有 Bearer 前缀的 Token

**示例**:
```java
when(request.getHeader("Authorization")).thenReturn("Bearer token.here");
jwtAuthenticationFilter.doFilterInternal(request, response, filterChain);
```

#### 2. 认证设置测试

- **shouldSetUserDetailsInAuthentication**: 设置用户详情到认证对象
- **shouldSetUserRole**: 设置用户角色

**示例**:
```java
Authentication auth = SecurityContextHolder.getContext().getAuthentication();
assertNotNull(auth);
assertEquals("testuser", auth.getName());
```

#### 3. 错误处理测试

- **shouldRejectInvalidToken**: 拒绝无效 Token
- **shouldHandleTokenValidationException**: 处理 Token 验证异常
- **shouldHandleTokenParsingException**: 处理 Token 解析异常

---

## 测试最佳实践

### 1. 测试隔离

每个测试方法应该是独立的，不依赖其他测试的执行顺序：

```java
@BeforeEach
void setUp() {
    SecurityContextHolder.clearContext(); // 清理安全上下文
}
```

### 2. 使用 Mock 对象

使用 Mockito 模拟依赖项，避免实际数据库或网络调用：

```java
@Mock
private JwtTokenProvider tokenProvider;

@Mock
private HttpServletRequest request;
```

### 3. 测试边界条件

确保测试覆盖边界情况和异常场景：

- ✅ 空值处理
- ✅ 无效输入
- ✅ 过期 Token
- ✅ 异常情况

### 4. 使用有意义的测试名称

使用 `@DisplayName` 注解提供清晰的测试描述：

```java
@Test
@DisplayName("应该成功生成 Token（使用 UserDetails）")
void shouldGenerateTokenWithUserDetails() {
    // ...
}
```

### 5. 验证关键行为

确保验证所有关键行为：

```java
verify(tokenProvider).validateToken(VALID_TOKEN);
verify(filterChain).doFilter(request, response);
```

---

## 常见问题

### Q1: 测试失败：Token 验证总是返回 false

**原因**: 可能是密钥不匹配或 Token 格式错误。

**解决方案**:
1. 检查测试中使用的密钥是否与 `application.yml` 中的配置一致
2. 确保 Token 格式正确（包含三部分：header.payload.signature）
3. 检查 Token 是否已过期

### Q2: SecurityContextHolder 中的认证信息未设置

**原因**: 可能是过滤器未正确执行或 Token 验证失败。

**解决方案**:
1. 确保在 `@BeforeEach` 中清理 SecurityContextHolder
2. 验证 Token 验证返回 true
3. 检查过滤器是否正确调用

### Q3: 测试中的 Token 过期时间设置

**原因**: 默认过期时间可能太长，不适合测试。

**解决方案**:
```java
ReflectionTestUtils.setField(jwtTokenProvider, "expiration", 100L); // 100毫秒
```

### Q4: Mock 对象未正确工作

**原因**: 可能未使用 `@ExtendWith(MockitoExtension.class)` 注解。

**解决方案**:
```java
@ExtendWith(MockitoExtension.class)
class JwtTokenProviderTest {
    // ...
}
```

### Q5: 如何测试 Token 过期场景

**示例**:
```java
@Test
void shouldRejectExpiredToken() throws InterruptedException {
    // 设置很短的过期时间
    ReflectionTestUtils.setField(jwtTokenProvider, "expiration", 100L);
    String token = jwtTokenProvider.generateToken("testuser", 1L);
    
    // 等待 Token 过期
    Thread.sleep(200);
    
    // 验证 Token 无效
    assertFalse(jwtTokenProvider.validateToken(token));
}
```

---

## 测试覆盖率目标

建议的测试覆盖率目标：

- **行覆盖率**: ≥ 90%
- **分支覆盖率**: ≥ 85%
- **方法覆盖率**: 100%

查看覆盖率报告：

```bash
mvn test jacoco:report
# 报告位置: target/site/jacoco/index.html
```

---

## 持续集成

在 CI/CD 流水线中运行测试：

```yaml
# .github/workflows/test.yml 示例
- name: Run JWT Tests
  run: |
    cd java-backend
    mvn test -Dtest=*Security*Test
```

---

## 相关文档

- [JWT 认证实现文档](../java-backend/src/main/java/com/alphapulse/common/security/README.md)
- [Spring Security 配置文档](../java-backend/src/main/java/com/alphapulse/config/SecurityConfig.java)
- [API 文档](./api.md)

---

## 附录：输入验证 / XSS / SQL 注入防护回归测试

除 JWT 相关测试外，项目还包含一组“输入验证与注入防护”的回归用例，用于证明接口不会因为恶意字符串导致 XSS 或 SQL 注入。

### Java（XSS 文本校验）

- **用例**: `java-backend/src/test/java/com/alphapulse/controller/StrategyControllerTest.java`
- **防护点**: `StrategyController` 相关文本字段会被 `Validators.validateSafeText` 拦截（如包含 `<script>` / `<img ... onerror=...>` 等），并由 `GlobalExceptionHandler` 统一返回业务错误码 `INVALID_PARAMETER`。

运行：

```bash
cd java-backend
mvn test -Dtest=StrategyControllerTest
```

### Python（日期参数“注入形态”校验 + DuckDB 参数绑定）

- **API 层（FastAPI / Pydantic）**: `python-engine/tests/integration/test_api.py`
  - **防护点**: `start/end` 等日期字段为 `date` 类型，诸如 `2023-01-01' OR 1=1 --` 会在解析阶段触发 422，无法进入存储层。
- **存储层（DuckDB）**: `python-engine/tests/integration/test_storage.py`
  - **防护点**: 查询使用参数绑定（`WHERE date >= ? AND date <= ?`），恶意字符串只会作为参数传入，不会被拼接进 SQL 模板。

运行：

```bash
cd python-engine
poetry run pytest -q tests/integration/test_api.py tests/integration/test_storage.py
```

## 更新日志

- **v1.0** (2025-01): 初始版本，包含基础测试用例和指南

---

## 贡献指南

添加新测试用例时，请遵循以下步骤：

1. 在相应的测试类中添加测试方法
2. 使用 `@DisplayName` 提供清晰的描述
3. 确保测试覆盖边界条件和异常场景
4. 更新本文档的相关章节
5. 运行所有测试确保通过

---

**最后更新**: 2025年1月  
**维护者**: AlphaPulse 开发团队

# API 文档

## Python 引擎 API

基础 URL: `http://localhost:8000`

API 文档: `http://localhost:8000/docs` (Swagger UI)

### 价格数据接口

#### GET /api/v1/prices/{symbol}

获取股票历史价格数据。

**路径参数:**
- `symbol` (string, required): 股票代码（如 000001）

**查询参数:**
- `start` (date, required): 开始日期 (YYYY-MM-DD)
- `end` (date, required): 结束日期 (YYYY-MM-DD)

**响应示例:**
```json
{
  "symbol": "000001",
  "start": "2023-01-01",
  "end": "2023-12-31",
  "count": 245,
  "data": [
    {
      "date": "2023-01-03",
      "open": 12.50,
      "high": 12.80,
      "low": 12.45,
      "close": 12.70,
      "volume": 1000000
    }
  ]
}
```

**限流:** 100次/分钟

### 指标计算接口

#### POST /api/v1/indicators/compute

计算技术指标。

**请求体:**
```json
{
  "symbol": "000001",
  "indicator": "RSI",
  "window": 14,
  "start": "2023-01-01",
  "end": "2023-12-31"
}
```

**支持的指标:**
- `SMA`: 简单移动平均线 (需要 `window` 参数)
- `EMA`: 指数移动平均线 (需要 `window` 参数)
- `RSI`: 相对强弱指标 (需要 `window` 参数，默认 14)
- `MACD`: MACD 指标 (可选 `fast=12`, `slow=26`, `signal=9`)

**响应示例:**
```json
{
  "symbol": "000001",
  "indicator": "RSI",
  "data": [
    {
      "date": "2023-01-03",
      "value": 55.5
    }
  ]
}
```

**限流:** 50次/分钟

### 回测接口

#### POST /api/v1/backtests/run

执行策略回测。

**请求体:**
```json
{
  "symbol": "000001",
  "strategy": "sma_cross",
  "fast": 5,
  "slow": 20,
  "initial_capital": 100000,
  "start": "2023-01-01",
  "end": "2023-12-31"
}
```

**响应示例:**
```json
{
  "symbol": "000001",
  "strategy": "sma_cross",
  "equity_curve": [
    {
      "date": "2023-01-03",
      "equity": 100000,
      "cash": 100000,
      "position": 0
    }
  ],
  "trades": [
    {
      "date": "2023-01-10",
      "action": "BUY",
      "price": 12.50,
      "quantity": 1000,
      "pnl": 0
    }
  ],
  "metrics": {
    "total_return": 0.15,
    "max_drawdown": -0.08,
    "sharpe_ratio": 1.2,
    "win_rate": 0.55
  }
}
```

**限流:** 10次/小时

## Java 后端 API

基础 URL: `http://localhost:8080`

### 认证

大部分接口需要 JWT Token 认证。在请求头中添加：

```
Authorization: Bearer <token>
```

### 用户接口

#### POST /api/users/register

用户注册。

**请求体:**
```json
{
  "username": "testuser",
  "email": "test@example.com",
  "password": "password123"
}
```

**响应:**
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "id": 1,
    "username": "testuser",
    "email": "test@example.com"
  }
}
```

**限流:** 5次/分钟 (基于IP)

#### POST /api/users/login

用户登录。

**请求体:**
```json
{
  "username": "testuser",
  "password": "password123"
}
```

**响应:**
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "user": {
      "id": 1,
      "username": "testuser",
      "email": "test@example.com"
    }
  }
}
```

**限流:** 5次/分钟 (基于IP)

#### GET /api/users/me

获取当前用户信息（需要认证）。

**响应:**
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "id": 1,
    "username": "testuser",
    "email": "test@example.com"
  }
}
```

### 账户接口

#### GET /api/accounts/{id}

获取账户信息（需要认证）。

**路径参数:**
- `id` (long): 账户ID

**响应:**
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "id": 1,
    "userId": 1,
    "balance": 100000.00,
    "initialBalance": 100000.00
  }
}
```

#### GET /api/accounts/user/{userId}

获取用户的所有账户（需要认证）。

#### POST /api/accounts

创建账户（需要认证）。

**请求体:**
```json
{
  "userId": 1,
  "initialBalance": 100000.00
}
```

#### POST /api/accounts/{id}/deposit

账户充值（需要认证）。

**请求体:**
```json
{
  "amount": 5000.00
}
```

#### POST /api/accounts/{id}/withdraw

账户提现（需要认证）。

**请求体:**
```json
{
  "amount": 2000.00
}
```

### 策略接口

#### GET /api/strategies

获取策略列表（需要认证）。

**查询参数:**
- `userId` (long, required): 用户ID

**响应:**
```json
{
  "code": 200,
  "message": "success",
  "data": [
    {
      "id": 1,
      "userId": 1,
      "name": "双均线策略",
      "parametersJson": {
        "fast": 5,
        "slow": 20
      }
    }
  ]
}
```

**限流:** 30次/分钟 (基于用户ID)

#### GET /api/strategies/{id}

获取策略详情（需要认证）。

#### POST /api/strategies

创建策略（需要认证）。

**请求体:**
```json
{
  "userId": 1,
  "name": "双均线策略",
  "parameters": {
    "fast": 5,
    "slow": 20
  }
}
```

#### PUT /api/strategies/{id}

更新策略（需要认证）。

#### DELETE /api/strategies/{id}

删除策略（需要认证）。

## 错误响应格式

所有 API 错误响应遵循统一格式：

```json
{
  "code": 400,
  "message": "错误描述",
  "data": null
}
```

**常见错误码:**
- `200`: 成功
- `400`: 请求参数错误
- `401`: 未认证
- `403`: 无权限
- `404`: 资源不存在
- `429`: 请求频率过高
- `500`: 服务器内部错误

## 限流说明

- 超过限流阈值时返回 `429 Too Many Requests`
- 响应头包含 `Retry-After` 提示重试时间
- 限流基于 IP 或用户ID，取决于接口配置

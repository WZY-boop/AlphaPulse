#!/usr/bin/env python3
"""
AlphaPulse 压力测试脚本
使用 Locust 进行 API 压力测试

安装依赖:
    pip install locust

运行方式:
    # 启动 Web UI (推荐)
    locust -f scripts/load_test.py --host=http://localhost:8081
    
    # 命令行模式
    locust -f scripts/load_test.py --host=http://localhost:8081 --headless -u 100 -r 10 -t 60s
    
    # 查看 Web UI: http://localhost:8089
"""

import random
import time
from locust import HttpUser, task, between, events
from typing import Optional

# 测试配置
BASE_URL = "http://localhost:8081"  # API Gateway 地址
TEST_SYMBOLS = ["000001", "000002", "600000", "600036", "000858"]
TEST_USERS = [
    {"username": f"testuser{i}", "password": "Test123456!"}
    for i in range(1, 11)
]


class AlphaPulseUser(HttpUser):
    """AlphaPulse 压力测试用户"""
    
    wait_time = between(1, 3)  # 用户操作间隔 1-3 秒
    token: Optional[str] = None
    
    def on_start(self):
        """用户启动时执行，模拟登录获取 Token"""
        # 随机选择一个测试用户
        user = random.choice(TEST_USERS)
        
        # 登录获取 Token
        response = self.client.post(
            "/api/users/login",
            json={
                "username": user["username"],
                "password": user["password"]
            },
            name="登录",
            catch_response=True
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("code") == 200 and "data" in data:
                self.token = data["data"].get("token")
                response.success()
            else:
                response.failure(f"登录失败: {data.get('message', '未知错误')}")
        else:
            response.failure(f"登录失败: HTTP {response.status_code}")
    
    @task(3)
    def get_price_data(self):
        """查询价格数据（高频操作）"""
        symbol = random.choice(TEST_SYMBOLS)
        start_date = "2023-01-01"
        end_date = "2023-12-31"
        
        response = self.client.get(
            f"/api/v1/prices?symbol={symbol}&start={start_date}&end={end_date}",
            name="查询价格数据",
            catch_response=True
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("code") == 200:
                response.success()
            else:
                response.failure(f"查询失败: {data.get('message')}")
        else:
            response.failure(f"查询失败: HTTP {response.status_code}")
    
    @task(2)
    def get_indicator(self):
        """计算技术指标"""
        symbol = random.choice(TEST_SYMBOLS)
        indicator = random.choice(["sma", "ema", "rsi", "macd"])
        period = random.choice([5, 10, 20, 30])
        
        headers = {}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        
        response = self.client.get(
            f"/api/v1/indicators/{indicator}?symbol={symbol}&period={period}",
            headers=headers,
            name="计算技术指标",
            catch_response=True
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("code") == 200:
                response.success()
            else:
                response.failure(f"计算失败: {data.get('message')}")
        else:
            response.failure(f"计算失败: HTTP {response.status_code}")
    
    @task(1)
    def run_backtest(self):
        """执行回测（低频但耗时操作）"""
        if not self.token:
            return
        
        symbol = random.choice(TEST_SYMBOLS)
        fast = random.choice([5, 10])
        slow = random.choice([20, 30])
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        response = self.client.post(
            "/api/v1/backtests/run",
            json={
                "symbol": symbol,
                "strategy": "sma_cross",
                "fast": fast,
                "slow": slow,
                "initial_capital": 100000,
                "start": "2023-01-01",
                "end": "2023-12-31"
            },
            headers=headers,
            name="执行回测",
            catch_response=True,
            timeout=30  # 回测可能需要较长时间
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("code") == 200:
                response.success()
            else:
                response.failure(f"回测失败: {data.get('message')}")
        elif response.status_code == 429:
            response.failure("触发限流")
        else:
            response.failure(f"回测失败: HTTP {response.status_code}")
    
    @task(2)
    def get_user_info(self):
        """获取用户信息（需要认证）"""
        if not self.token:
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        response = self.client.get(
            "/api/users/me",
            headers=headers,
            name="获取用户信息",
            catch_response=True
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("code") == 200:
                response.success()
            else:
                response.failure(f"获取失败: {data.get('message')}")
        else:
            response.failure(f"获取失败: HTTP {response.status_code}")
    
    @task(1)
    def get_strategies(self):
        """获取策略列表（需要认证）"""
        if not self.token:
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        response = self.client.get(
            "/api/strategies",
            headers=headers,
            name="获取策略列表",
            catch_response=True
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("code") == 200:
                response.success()
            else:
                response.failure(f"获取失败: {data.get('message')}")
        else:
            response.failure(f"获取失败: HTTP {response.status_code}")


@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """测试开始时的回调"""
    print("=" * 60)
    print("AlphaPulse 压力测试开始")
    print(f"目标服务器: {environment.host}")
    print("=" * 60)


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """测试结束时的回调"""
    print("=" * 60)
    print("AlphaPulse 压力测试结束")
    print("=" * 60)
    
    # 输出统计信息
    stats = environment.stats
    print("\n关键指标:")
    print(f"  总请求数: {stats.total.num_requests}")
    print(f"  总失败数: {stats.total.num_failures}")
    print(f"  失败率: {stats.total.fail_ratio * 100:.2f}%")
    print(f"  平均响应时间: {stats.total.avg_response_time:.2f}ms")
    print(f"  最小响应时间: {stats.total.min_response_time:.2f}ms")
    print(f"  最大响应时间: {stats.total.max_response_time:.2f}ms")
    print(f"  中位数响应时间: {stats.total.median_response_time:.2f}ms")
    print(f"  95% 响应时间: {stats.total.get_response_time_percentile(0.95):.2f}ms")
    print(f"  99% 响应时间: {stats.total.get_response_time_percentile(0.99):.2f}ms")
    print(f"  RPS (每秒请求数): {stats.total.total_rps:.2f}")

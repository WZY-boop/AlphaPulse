"""Consul服务注册中间件。

在应用启动时自动注册服务到Consul，并在关闭时注销。
"""

import os
import socket
import logging
import atexit
from typing import Optional
import aiohttp
import asyncio

logger = logging.getLogger(__name__)


class ConsulRegistry:
    """Consul服务注册器。"""
    
    def __init__(
        self,
        consul_host: str = "consul",
        consul_port: int = 8500,
        service_name: str = "quant-engine",
        service_port: int = 8000,
        health_check_path: str = "/health",
        health_check_interval: str = "10s",
    ):
        """初始化Consul注册器。
        
        Args:
            consul_host: Consul服务器地址
            consul_port: Consul服务器端口
            service_name: 服务名称
            service_port: 服务端口
            health_check_path: 健康检查路径
            health_check_interval: 健康检查间隔
        """
        self.consul_host = consul_host
        self.consul_port = consul_port
        self.service_name = service_name
        self.service_port = service_port
        self.health_check_path = health_check_path
        self.health_check_interval = health_check_interval
        self.service_id: Optional[str] = None
        self.consul_url = f"http://{consul_host}:{consul_port}"
        
    def _get_local_ip(self) -> str:
        """获取本地IP地址。"""
        try:
            # 连接到外部地址以获取本地IP
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            # 如果失败，尝试获取主机名
            return socket.gethostname()
    
    async def register(self) -> bool:
        """注册服务到Consul。"""
        try:
            # 获取服务IP地址
            service_ip = os.getenv("SERVICE_IP", self._get_local_ip())
            
            # 生成服务ID（使用服务名-IP-端口格式）
            self.service_id = f"{self.service_name}-{service_ip}-{self.service_port}"
            
            # 构建健康检查URL
            health_check_url = f"http://{service_ip}:{self.service_port}{self.health_check_path}"
            
            # 服务注册数据
            service_data = {
                "ID": self.service_id,
                "Name": self.service_name,
                "Tags": [
                    f"version={os.getenv('APP_VERSION', '1.0.0')}",
                    f"environment={os.getenv('ENVIRONMENT', 'production')}",
                ],
                "Address": service_ip,
                "Port": self.service_port,
                "Check": {
                    "HTTP": health_check_url,
                    "Interval": self.health_check_interval,
                    "Timeout": "5s",
                    "DeregisterCriticalServiceAfter": "30s",
                },
            }
            
            # 注册服务
            async with aiohttp.ClientSession() as session:
                url = f"{self.consul_url}/v1/agent/service/register"
                async with session.put(url, json=service_data) as response:
                    if response.status == 200:
                        logger.info(
                            f"Successfully registered service {self.service_name} "
                            f"(ID: {self.service_id}) to Consul at {self.consul_url}"
                        )
                        return True
                    else:
                        error_text = await response.text()
                        logger.error(
                            f"Failed to register service to Consul: "
                            f"{response.status} - {error_text}"
                        )
                        return False
                        
        except Exception as e:
            logger.error(f"Error registering service to Consul: {e}", exc_info=True)
            return False
    
    async def deregister(self) -> bool:
        """从Consul注销服务。"""
        if not self.service_id:
            return True
            
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.consul_url}/v1/agent/service/deregister/{self.service_id}"
                async with session.put(url) as response:
                    if response.status == 200:
                        logger.info(
                            f"Successfully deregistered service {self.service_id} from Consul"
                        )
                        return True
                    else:
                        error_text = await response.text()
                        logger.warning(
                            f"Failed to deregister service from Consul: "
                            f"{response.status} - {error_text}"
                        )
                        return False
                        
        except Exception as e:
            logger.error(f"Error deregistering service from Consul: {e}", exc_info=True)
            return False


# 全局注册器实例
_registry: Optional[ConsulRegistry] = None


def create_registry() -> ConsulRegistry:
    """创建Consul注册器实例。"""
    global _registry
    if _registry is None:
        _registry = ConsulRegistry(
            consul_host=os.getenv("CONSUL_HOST", "consul"),
            consul_port=int(os.getenv("CONSUL_PORT", "8500")),
            service_name=os.getenv("SERVICE_NAME", "quant-engine"),
            service_port=int(os.getenv("SERVICE_PORT", "8000")),
            health_check_path=os.getenv("HEALTH_CHECK_PATH", "/health"),
            health_check_interval=os.getenv("HEALTH_CHECK_INTERVAL", "10s"),
        )
    return _registry


async def register_service() -> bool:
    """注册服务到Consul（异步）。"""
    registry = create_registry()
    return await registry.register()


async def deregister_service() -> bool:
    """从Consul注销服务（异步）。"""
    if _registry:
        return await _registry.deregister()
    return True


def register_service_sync() -> bool:
    """注册服务到Consul（同步，用于启动时）。"""
    try:
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(register_service())
    except RuntimeError:
        # 如果没有事件循环，创建一个新的
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(register_service())
        finally:
            loop.close()


def deregister_service_sync() -> bool:
    """从Consul注销服务（同步，用于关闭时）。"""
    try:
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(deregister_service())
    except RuntimeError:
        # 如果没有事件循环，创建一个新的
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(deregister_service())
        finally:
            loop.close()


# 注册退出时的清理函数
atexit.register(deregister_service_sync)

# Python 量化引擎层

## 概述

Python 量化引擎层采用 Ports & Adapters（六边形架构）设计，实现核心业务逻辑与外部依赖的解耦。

## 目录结构

- `src/alphapulse/domain/` - 领域模型层（纯业务逻辑，无 IO）
- `src/alphapulse/ports/` - 端口层（抽象接口）
- `src/alphapulse/adapters/` - 适配器层（具体实现）
- `src/alphapulse/app/` - 应用层（用例编排）
- `src/alphapulse/api/` - FastAPI HTTP 层
- `tests/` - 测试目录
- `notebooks/` - Jupyter Notebooks（研究用）
- `scripts/` - 脚本工具

## 快速开始

```bash
# 安装依赖
poetry install

# 运行开发服务器
poetry run uvicorn alphapulse.api.main:app --reload

# 运行测试
poetry run pytest
```

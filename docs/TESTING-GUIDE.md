# 测试运行指南

本文档说明如何运行测试并验证代码覆盖率是否达标。

## 目录

- [Python 引擎测试](#python-引擎测试)
- [Java 后端测试](#java-后端测试)
- [覆盖率报告查看](#覆盖率报告查看)
- [常见问题](#常见问题)

---

## Python 引擎测试

### 前置要求

1. 确保已安装 Python 3.11+
2. 确保已安装 Poetry
3. 安装项目依赖：

```bash
cd python-engine
poetry install
```

### 运行所有测试

```bash
# 在 python-engine 目录下
poetry run pytest
```

### 运行特定测试

```bash
# 运行单元测试
poetry run pytest tests/unit/

# 运行集成测试
poetry run pytest tests/integration/

# 运行特定测试文件
poetry run pytest tests/unit/test_backtest.py

# 运行特定测试函数
poetry run pytest tests/unit/test_backtest.py::test_backtest_basic
```

### 查看覆盖率报告

#### 1. 终端报告（自动显示）

运行测试时会自动在终端显示覆盖率报告：

```bash
poetry run pytest
```

输出示例：
```
---------- coverage: platform win32, python 3.11.0 -----------
Name                                    Stmts   Miss  Cover   Missing
---------------------------------------------------------------------
src/alphapulse/app/backtest/engine.py     150     10    93%   45-50, 120-125
src/alphapulse/domain/indicators.py        80      5    94%   30-35
---------------------------------------------------------------------
TOTAL                                     500     50    90%
```

#### 2. HTML 报告（推荐）

生成并查看 HTML 报告：

```bash
# 运行测试并生成 HTML 报告
poetry run pytest

# 打开 HTML 报告
# Windows
start htmlcov/index.html

# macOS
open htmlcov/index.html

# Linux
xdg-open htmlcov/index.html
```

HTML 报告位置：`python-engine/htmlcov/index.html`

#### 3. XML 报告

XML 报告用于 CI/CD 集成：

```bash
poetry run pytest
# XML 报告自动生成在: python-engine/coverage.xml
```

### 覆盖率阈值

- **目标覆盖率**: ≥ 80%
- **失败阈值**: 如果覆盖率低于 80%，测试会失败并阻止提交

### 仅检查覆盖率（不运行测试）

```bash
# 使用 coverage 命令直接检查
poetry run coverage report --fail-under=80
```

---

## Java 后端测试

### 前置要求

1. 确保已安装 JDK 17+
2. 确保已安装 Maven 3.6+
3. 确保 MySQL 数据库运行（用于集成测试）

### 运行所有测试

```bash
# 在 java-backend 目录下
mvn clean test
```

### 运行特定测试

```bash
# 运行特定测试类
mvn test -Dtest=UserServiceTest

# 运行特定测试方法
mvn test -Dtest=UserServiceTest#testRegisterUser

# 运行所有服务测试
mvn test -Dtest=*ServiceTest

# 运行所有控制器测试
mvn test -Dtest=*ControllerTest
```

### 查看覆盖率报告

#### 1. 终端报告

运行测试时会自动在终端显示覆盖率信息：

```bash
mvn clean test
```

#### 2. HTML 报告（推荐）

生成并查看 HTML 报告：

```bash
# 运行测试并生成报告
mvn clean test jacoco:report

# 打开 HTML 报告
# Windows
start target/site/jacoco/index.html

# macOS
open target/site/jacoco/index.html

# Linux
xdg-open target/site/jacoco/index.html
```

HTML 报告位置：`java-backend/target/site/jacoco/index.html`

#### 3. XML 报告

XML 报告用于 CI/CD 集成：

```bash
mvn clean test jacoco:report
# XML 报告位置: java-backend/target/site/jacoco/jacoco.xml
```

### 覆盖率阈值检查

检查覆盖率是否达标：

```bash
# 运行测试并检查覆盖率阈值
mvn clean test jacoco:check
```

- **目标覆盖率**: ≥ 70%
- **失败阈值**: 如果覆盖率低于 70%，构建会失败

### 跳过覆盖率检查（仅用于调试）

```bash
# 运行测试但不检查覆盖率阈值
mvn clean test -DskipTests=false -Djacoco.skip=false
```

---

## 覆盖率报告查看

### Python 覆盖率报告解读

#### 终端报告字段说明

- **Stmts**: 总语句数
- **Miss**: 未覆盖的语句数
- **Cover**: 覆盖率百分比
- **Missing**: 未覆盖的行号范围

#### HTML 报告功能

1. **文件列表视图**: 显示所有文件的覆盖率
2. **文件详情视图**: 点击文件查看逐行覆盖率
   - 绿色背景：已覆盖
   - 红色背景：未覆盖
   - 黄色背景：部分覆盖（如条件分支）

### Java 覆盖率报告解读

#### HTML 报告功能

1. **包视图**: 显示每个包的覆盖率
2. **类视图**: 显示每个类的覆盖率
3. **方法视图**: 显示每个方法的覆盖率
4. **行覆盖率**: 显示每行的覆盖状态
   - 绿色：已覆盖
   - 红色：未覆盖
   - 黄色：部分覆盖

#### 覆盖率指标

- **Line Coverage**: 行覆盖率
- **Branch Coverage**: 分支覆盖率
- **Method Coverage**: 方法覆盖率
- **Class Coverage**: 类覆盖率

---

## 常见问题

### Python 测试问题

#### Q: 测试失败，提示覆盖率不足 80%

**A**: 需要补充测试用例。查看 HTML 报告找出未覆盖的代码，然后添加相应的测试。

```bash
# 查看详细报告
poetry run pytest --cov-report=html
start htmlcov/index.html
```

#### Q: 如何排除某些文件不计入覆盖率？

**A**: 编辑 `.coveragerc` 文件，在 `omit` 部分添加要排除的文件模式。

#### Q: 如何临时降低覆盖率阈值？

**A**: 运行测试时覆盖配置：

```bash
poetry run pytest --cov-fail-under=70
```

### Java 测试问题

#### Q: 测试失败，提示覆盖率不足 70%

**A**: 需要补充测试用例。查看 HTML 报告找出未覆盖的代码。

```bash
# 查看详细报告
mvn clean test jacoco:report
start target/site/jacoco/index.html
```

#### Q: 如何修改覆盖率阈值？

**A**: 编辑 `pom.xml` 中的 JaCoCo 配置，修改 `<minimum>0.70</minimum>` 的值。

#### Q: 测试需要数据库连接怎么办？

**A**: 
1. 确保 MySQL 运行
2. 配置 `application-dev.yml` 中的数据库连接
3. 或使用 H2 内存数据库进行测试（需要修改配置）

#### Q: 如何跳过某些类不计入覆盖率？

**A**: 在 `pom.xml` 的 JaCoCo 配置中添加排除规则：

```xml
<configuration>
    <excludes>
        <exclude>**/config/**</exclude>
        <exclude>**/dto/**</exclude>
    </excludes>
</configuration>
```

### 通用问题

#### Q: CI/CD 中如何查看覆盖率报告？

**A**: 
- Python: 查看 GitHub Actions 的 Artifacts，下载 `coverage-report` 
- Java: 查看 GitHub Actions 的 Artifacts，下载 `coverage-report`

#### Q: 如何提高覆盖率？

**A**: 
1. 查看覆盖率报告，找出未覆盖的代码
2. 为未覆盖的代码编写测试用例
3. 特别关注：
   - 边界条件
   - 错误处理路径
   - 条件分支
   - 异常情况

---

## 快速参考

### Python 测试命令速查

```bash
# 运行所有测试
poetry run pytest

# 运行测试并显示详细输出
poetry run pytest -v

# 运行测试并显示覆盖率
poetry run pytest --cov=src/alphapulse --cov-report=term-missing

# 只运行失败的测试
poetry run pytest --lf

# 运行测试并停止在第一个失败
poetry run pytest -x
```

### Java 测试命令速查

```bash
# 运行所有测试
mvn clean test

# 运行测试并生成报告
mvn clean test jacoco:report

# 检查覆盖率阈值
mvn clean test jacoco:check

# 跳过测试
mvn clean install -DskipTests

# 运行特定测试
mvn test -Dtest=UserServiceTest
```

---

## 下一步

1. 运行测试验证当前覆盖率
2. 查看覆盖率报告，找出未覆盖的代码
3. 补充测试用例提高覆盖率
4. 确保 CI/CD 中覆盖率检查正常工作

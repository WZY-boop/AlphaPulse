#!/bin/bash
# Linux/macOS Shell 脚本 - 快速运行测试
# 用法: ./run_tests.sh [python|java|all]

set -e

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON_ENGINE_DIR="$ROOT_DIR/python-engine"
JAVA_BACKEND_DIR="$ROOT_DIR/java-backend"

usage() {
    cat << EOF
测试运行脚本使用说明
==================

用法: $0 [命令]

命令:
    python      - 运行 Python 引擎测试
    java        - 运行 Java 后端测试
    all         - 运行所有测试

示例:
    $0 python
    $0 java
    $0 all

覆盖率阈值:
    Python: ≥ 80%
    Java:   ≥ 70%

详细文档: docs/TESTING-GUIDE.md
EOF
}

run_python_tests() {
    echo "============================================================"
    echo "运行 Python 引擎测试"
    echo "============================================================"
    cd "$PYTHON_ENGINE_DIR"
    
    if ! command -v poetry &> /dev/null; then
        echo "❌ 错误: 未找到 Poetry，请先安装 Poetry"
        echo "   安装方法: https://python-poetry.org/docs/#installation"
        return 1
    fi
    
    echo ""
    echo "📝 运行测试中..."
    poetry run pytest -v
    
    if [ $? -eq 0 ]; then
        echo ""
        echo "✅ Python 测试通过！"
        echo ""
        echo "📊 HTML 覆盖率报告: $PYTHON_ENGINE_DIR/htmlcov/index.html"
        echo "📊 XML 覆盖率报告: $PYTHON_ENGINE_DIR/coverage.xml"
        return 0
    else
        echo ""
        echo "❌ Python 测试失败！"
        return 1
    fi
}

run_java_tests() {
    echo ""
    echo "============================================================"
    echo "运行 Java 后端测试"
    echo "============================================================"
    cd "$JAVA_BACKEND_DIR"
    
    if ! command -v mvn &> /dev/null; then
        echo "❌ 错误: 未找到 Maven，请先安装 Maven"
        echo "   安装方法: https://maven.apache.org/install.html"
        return 1
    fi
    
    echo ""
    echo "📝 运行测试中..."
    mvn clean test jacoco:report jacoco:check
    
    if [ $? -eq 0 ]; then
        echo ""
        echo "✅ Java 测试通过！"
        echo ""
        echo "📊 HTML 覆盖率报告: $JAVA_BACKEND_DIR/target/site/jacoco/index.html"
        echo "📊 XML 覆盖率报告: $JAVA_BACKEND_DIR/target/site/jacoco/jacoco.xml"
        return 0
    else
        echo ""
        echo "❌ Java 测试失败！"
        return 1
    fi
}

if [ $# -eq 0 ]; then
    usage
    exit 1
fi

case "$1" in
    python)
        run_python_tests
        exit $?
        ;;
    java)
        run_java_tests
        exit $?
        ;;
    all)
        run_python_tests
        PYTHON_RESULT=$?
        run_java_tests
        JAVA_RESULT=$?
        
        echo ""
        echo "============================================================"
        echo "测试总结"
        echo "============================================================"
        if [ $PYTHON_RESULT -eq 0 ]; then
            echo "Python 测试: ✅ 通过"
        else
            echo "Python 测试: ❌ 失败"
        fi
        if [ $JAVA_RESULT -eq 0 ]; then
            echo "Java 测试: ✅ 通过"
        else
            echo "Java 测试: ❌ 失败"
        fi
        
        if [ $PYTHON_RESULT -eq 0 ] && [ $JAVA_RESULT -eq 0 ]; then
            exit 0
        else
            exit 1
        fi
        ;;
    *)
        echo "❌ 未知命令: $1"
        usage
        exit 1
        ;;
esac

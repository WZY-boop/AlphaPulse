#!/usr/bin/env python3
"""
测试运行脚本 - 快速运行测试并查看覆盖率
"""
import subprocess
import sys
import os
from pathlib import Path

# 项目根目录
ROOT_DIR = Path(__file__).parent.parent
PYTHON_ENGINE_DIR = ROOT_DIR / "python-engine"
JAVA_BACKEND_DIR = ROOT_DIR / "java-backend"


def run_python_tests():
    """运行 Python 引擎测试"""
    print("=" * 60)
    print("运行 Python 引擎测试")
    print("=" * 60)
    
    os.chdir(PYTHON_ENGINE_DIR)
    
    # 检查是否安装了 poetry
    try:
        subprocess.run(["poetry", "--version"], check=True, capture_output=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ 错误: 未找到 Poetry，请先安装 Poetry")
        print("   安装方法: https://python-poetry.org/docs/#installation")
        return False
    
    # 运行测试
    print("\n📝 运行测试中...")
    result = subprocess.run(
        ["poetry", "run", "pytest", "-v"],
        cwd=PYTHON_ENGINE_DIR
    )
    
    if result.returncode == 0:
        print("\n✅ Python 测试通过！")
        print(f"\n📊 HTML 覆盖率报告: {PYTHON_ENGINE_DIR / 'htmlcov' / 'index.html'}")
        print(f"📊 XML 覆盖率报告: {PYTHON_ENGINE_DIR / 'coverage.xml'}")
        return True
    else:
        print("\n❌ Python 测试失败！")
        return False


def run_java_tests():
    """运行 Java 后端测试"""
    print("\n" + "=" * 60)
    print("运行 Java 后端测试")
    print("=" * 60)
    
    os.chdir(JAVA_BACKEND_DIR)
    
    # 检查是否安装了 maven
    try:
        subprocess.run(["mvn", "--version"], check=True, capture_output=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ 错误: 未找到 Maven，请先安装 Maven")
        print("   安装方法: https://maven.apache.org/install.html")
        return False
    
    # 运行测试
    print("\n📝 运行测试中...")
    result = subprocess.run(
        ["mvn", "clean", "test", "jacoco:report", "jacoco:check"],
        cwd=JAVA_BACKEND_DIR
    )
    
    if result.returncode == 0:
        print("\n✅ Java 测试通过！")
        print(f"\n📊 HTML 覆盖率报告: {JAVA_BACKEND_DIR / 'target' / 'site' / 'jacoco' / 'index.html'}")
        print(f"📊 XML 覆盖率报告: {JAVA_BACKEND_DIR / 'target' / 'site' / 'jacoco' / 'jacoco.xml'}")
        return True
    else:
        print("\n❌ Java 测试失败！")
        return False


def open_coverage_report(project_type):
    """打开覆盖率报告"""
    if project_type == "python":
        report_path = PYTHON_ENGINE_DIR / "htmlcov" / "index.html"
        if report_path.exists():
            import webbrowser
            webbrowser.open(f"file://{report_path.absolute()}")
            print(f"✅ 已打开 Python 覆盖率报告")
        else:
            print("❌ 覆盖率报告不存在，请先运行测试")
    elif project_type == "java":
        report_path = JAVA_BACKEND_DIR / "target" / "site" / "jacoco" / "index.html"
        if report_path.exists():
            import webbrowser
            webbrowser.open(f"file://{report_path.absolute()}")
            print(f"✅ 已打开 Java 覆盖率报告")
        else:
            print("❌ 覆盖率报告不存在，请先运行测试")


def main():
    """主函数"""
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "python":
            run_python_tests()
        elif command == "java":
            run_java_tests()
        elif command == "all":
            python_ok = run_python_tests()
            java_ok = run_java_tests()
            
            print("\n" + "=" * 60)
            print("测试总结")
            print("=" * 60)
            print(f"Python 测试: {'✅ 通过' if python_ok else '❌ 失败'}")
            print(f"Java 测试: {'✅ 通过' if java_ok else '❌ 失败'}")
            
            if python_ok and java_ok:
                sys.exit(0)
            else:
                sys.exit(1)
        elif command == "open-python":
            open_coverage_report("python")
        elif command == "open-java":
            open_coverage_report("java")
        else:
            print(f"❌ 未知命令: {command}")
            print_usage()
            sys.exit(1)
    else:
        print_usage()


def print_usage():
    """打印使用说明"""
    print("""
测试运行脚本使用说明
==================

用法:
    python scripts/run_tests.py [命令]

命令:
    python      - 运行 Python 引擎测试
    java        - 运行 Java 后端测试
    all         - 运行所有测试
    open-python - 打开 Python 覆盖率报告
    open-java   - 打开 Java 覆盖率报告

示例:
    python scripts/run_tests.py python
    python scripts/run_tests.py java
    python scripts/run_tests.py all
    python scripts/run_tests.py open-python

覆盖率阈值:
    Python: ≥ 80%
    Java:   ≥ 70%

详细文档: docs/TESTING-GUIDE.md
""")


if __name__ == "__main__":
    main()

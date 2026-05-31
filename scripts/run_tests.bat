@echo off
REM Windows 批处理脚本 - 快速运行测试
REM 用法: run_tests.bat [python|java|all]

setlocal

set ROOT_DIR=%~dp0..
set PYTHON_ENGINE_DIR=%ROOT_DIR%\python-engine
set JAVA_BACKEND_DIR=%ROOT_DIR%\java-backend

if "%1"=="" (
    echo.
    echo 测试运行脚本使用说明
    echo ==================
    echo.
    echo 用法: run_tests.bat [命令]
    echo.
    echo 命令:
    echo   python      - 运行 Python 引擎测试
    echo   java        - 运行 Java 后端测试
    echo   all         - 运行所有测试
    echo.
    echo 示例:
    echo   run_tests.bat python
    echo   run_tests.bat java
    echo   run_tests.bat all
    echo.
    echo 覆盖率阈值:
    echo   Python: ^>= 80%%
    echo   Java:   ^>= 70%%
    echo.
    echo 详细文档: docs\TESTING-GUIDE.md
    exit /b 1
)

if "%1"=="python" (
    echo ============================================================
    echo 运行 Python 引擎测试
    echo ============================================================
    cd /d "%PYTHON_ENGINE_DIR%"
    poetry run pytest -v
    if %ERRORLEVEL% EQU 0 (
        echo.
        echo ✅ Python 测试通过！
        echo.
        echo 📊 HTML 覆盖率报告: %PYTHON_ENGINE_DIR%\htmlcov\index.html
        echo 📊 XML 覆盖率报告: %PYTHON_ENGINE_DIR%\coverage.xml
    ) else (
        echo.
        echo ❌ Python 测试失败！
        exit /b 1
    )
    exit /b 0
)

if "%1"=="java" (
    echo ============================================================
    echo 运行 Java 后端测试
    echo ============================================================
    cd /d "%JAVA_BACKEND_DIR%"
    mvn clean test jacoco:report jacoco:check
    if %ERRORLEVEL% EQU 0 (
        echo.
        echo ✅ Java 测试通过！
        echo.
        echo 📊 HTML 覆盖率报告: %JAVA_BACKEND_DIR%\target\site\jacoco\index.html
        echo 📊 XML 覆盖率报告: %JAVA_BACKEND_DIR%\target\site\jacoco\jacoco.xml
    ) else (
        echo.
        echo ❌ Java 测试失败！
        exit /b 1
    )
    exit /b 0
)

if "%1"=="all" (
    call %0 python
    set PYTHON_RESULT=%ERRORLEVEL%
    call %0 java
    set JAVA_RESULT=%ERRORLEVEL%
    
    echo.
    echo ============================================================
    echo 测试总结
    echo ============================================================
    if %PYTHON_RESULT% EQU 0 (
        echo Python 测试: ✅ 通过
    ) else (
        echo Python 测试: ❌ 失败
    )
    if %JAVA_RESULT% EQU 0 (
        echo Java 测试: ✅ 通过
    ) else (
        echo Java 测试: ❌ 失败
    )
    
    if %PYTHON_RESULT% EQU 0 if %JAVA_RESULT% EQU 0 (
        exit /b 0
    ) else (
        exit /b 1
    )
)

echo ❌ 未知命令: %1
exit /b 1

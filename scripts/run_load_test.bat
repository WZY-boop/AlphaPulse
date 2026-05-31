@echo off
REM AlphaPulse 压力测试快速启动脚本 (Windows)
REM 使用方法: scripts\run_load_test.bat

echo ========================================
echo AlphaPulse 压力测试工具
echo ========================================
echo.

REM 检查 Locust 是否安装
python -c "import locust" 2>nul
if errorlevel 1 (
    echo [错误] Locust 未安装，正在安装...
    pip install locust
    if errorlevel 1 (
        echo [错误] Locust 安装失败，请手动运行: pip install locust
        pause
        exit /b 1
    )
    echo [成功] Locust 安装完成
    echo.
)

REM 检查 API 服务是否运行
echo [检查] 正在检查 API 服务状态...
python -c "import requests; requests.get('http://localhost:8081/health', timeout=2)" >nul 2>&1
if errorlevel 1 (
    echo [警告] API 服务 (http://localhost:8081) 似乎未运行
    echo [提示] 请确保以下服务已启动:
    echo    - API Gateway (端口 8081)
    echo    - Python Engine (端口 8000)
    echo    - Java Backend (端口 8080)
    echo    - Redis (端口 6379)
    echo    - MySQL (端口 3306)
    echo.
    set /p continue="是否继续? (y/n): "
    if /i not "%continue%"=="y" (
        exit /b 1
    )
) else (
    echo [成功] API 服务运行正常
    echo.
)

REM 选择运行模式
echo 请选择运行模式:
echo   1. Web UI 模式 (推荐，可视化界面)
echo   2. 命令行模式 (快速测试)
echo   3. 自定义参数
echo.
set /p mode="请输入选项 (1/2/3): "

if "%mode%"=="1" (
    echo.
    echo [启动] Web UI 模式
    echo [提示] 启动后访问 http://localhost:8089
    echo.
    locust -f scripts\load_test.py --host=http://localhost:8081
) else if "%mode%"=="2" (
    echo.
    echo [启动] 命令行模式 (50用户, 5用户/秒, 30秒)
    echo.
    locust -f scripts\load_test.py --host=http://localhost:8081 --headless -u 50 -r 5 -t 30s --html=load_test_report.html
    echo.
    echo [完成] 测试报告已保存到: load_test_report.html
) else if "%mode%"=="3" (
    echo.
    set /p users="并发用户数 (默认 100): "
    if "%users%"=="" set users=100
    set /p rate="用户增长速率/秒 (默认 10): "
    if "%rate%"=="" set rate=10
    set /p time="测试时长/秒 (默认 60): "
    if "%time%"=="" set time=60
    echo.
    echo [启动] 自定义模式: %users% 用户, %rate% 用户/秒, %time% 秒
    echo.
    locust -f scripts\load_test.py --host=http://localhost:8081 --headless -u %users% -r %rate% -t %time%s --html=load_test_report.html
    echo.
    echo [完成] 测试报告已保存到: load_test_report.html
) else (
    echo [错误] 无效选项
    pause
    exit /b 1
)

pause

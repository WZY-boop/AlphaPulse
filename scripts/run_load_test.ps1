# AlphaPulse 压力测试快速启动脚本 (PowerShell)
# 使用方法: .\scripts\run_load_test.ps1

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "AlphaPulse 压力测试工具" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 检查 Locust 是否安装
try {
    python -c "import locust" 2>$null
    if ($LASTEXITCODE -ne 0) { throw }
    Write-Host "[成功] Locust 已安装" -ForegroundColor Green
} catch {
    Write-Host "[错误] Locust 未安装，正在安装..." -ForegroundColor Yellow
    pip install locust
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[错误] Locust 安装失败，请手动运行: pip install locust" -ForegroundColor Red
        Read-Host "按 Enter 键退出"
        exit 1
    }
    Write-Host "[成功] Locust 安装完成" -ForegroundColor Green
    Write-Host ""
}

# 检查 API 服务是否运行
Write-Host "[检查] 正在检查 API 服务状态..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8081/health" -TimeoutSec 2 -UseBasicParsing -ErrorAction Stop
    Write-Host "[成功] API 服务运行正常" -ForegroundColor Green
    Write-Host ""
} catch {
    Write-Host "[警告] API 服务 (http://localhost:8081) 似乎未运行" -ForegroundColor Yellow
    Write-Host "[提示] 请确保以下服务已启动:" -ForegroundColor Yellow
    Write-Host "   - API Gateway (端口 8081)" -ForegroundColor Yellow
    Write-Host "   - Python Engine (端口 8000)" -ForegroundColor Yellow
    Write-Host "   - Java Backend (端口 8080)" -ForegroundColor Yellow
    Write-Host "   - Redis (端口 6379)" -ForegroundColor Yellow
    Write-Host "   - MySQL (端口 3306)" -ForegroundColor Yellow
    Write-Host ""
    $continue = Read-Host "是否继续? (y/n)"
    if ($continue -ne "y" -and $continue -ne "Y") {
        exit 1
    }
    Write-Host ""
}

# 选择运行模式
Write-Host "请选择运行模式:" -ForegroundColor Cyan
Write-Host "  1. Web UI 模式 (推荐，可视化界面)" -ForegroundColor White
Write-Host "  2. 命令行模式 (快速测试)" -ForegroundColor White
Write-Host "  3. 自定义参数" -ForegroundColor White
Write-Host ""
$mode = Read-Host "请输入选项 (1/2/3)"

switch ($mode) {
    "1" {
        Write-Host ""
        Write-Host "[启动] Web UI 模式" -ForegroundColor Green
        Write-Host "[提示] 启动后访问 http://localhost:8089" -ForegroundColor Yellow
        Write-Host ""
        locust -f scripts\load_test.py --host=http://localhost:8081
    }
    "2" {
        Write-Host ""
        Write-Host "[启动] 命令行模式 (50用户, 5用户/秒, 30秒)" -ForegroundColor Green
        Write-Host ""
        locust -f scripts\load_test.py --host=http://localhost:8081 --headless -u 50 -r 5 -t 30s --html=load_test_report.html
        Write-Host ""
        Write-Host "[完成] 测试报告已保存到: load_test_report.html" -ForegroundColor Green
    }
    "3" {
        Write-Host ""
        $users = Read-Host "并发用户数 (默认 100)"
        if ([string]::IsNullOrWhiteSpace($users)) { $users = 100 }
        $rate = Read-Host "用户增长速率/秒 (默认 10)"
        if ([string]::IsNullOrWhiteSpace($rate)) { $rate = 10 }
        $time = Read-Host "测试时长/秒 (默认 60)"
        if ([string]::IsNullOrWhiteSpace($time)) { $time = 60 }
        Write-Host ""
        Write-Host "[启动] 自定义模式: $users 用户, $rate 用户/秒, ${time}秒" -ForegroundColor Green
        Write-Host ""
        locust -f scripts\load_test.py --host=http://localhost:8081 --headless -u $users -r $rate -t ${time}s --html=load_test_report.html
        Write-Host ""
        Write-Host "[完成] 测试报告已保存到: load_test_report.html" -ForegroundColor Green
    }
    default {
        Write-Host "[错误] 无效选项" -ForegroundColor Red
        Read-Host "按 Enter 键退出"
        exit 1
    }
}

Read-Host "`n按 Enter 键退出"

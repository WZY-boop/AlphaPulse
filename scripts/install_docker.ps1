# Docker Desktop 安装脚本
# 说明：Docker Desktop 默认安装到 C:\Program Files\Docker，不支持自定义安装路径
# 但可以将安装程序复制到指定位置，并配置数据目录到 E 盘

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Docker Desktop 安装助手" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$installerPath = "D:\Downloads\Docker Desktop Installer.exe"
$targetDir = "E:\APP\Docker"
$targetInstaller = "$targetDir\Docker Desktop Installer.exe"

# 检查安装程序是否存在
if (-not (Test-Path $installerPath)) {
    Write-Host "[错误] 安装程序不存在: $installerPath" -ForegroundColor Red
    Write-Host "请确认文件路径是否正确" -ForegroundColor Yellow
    exit 1
}

Write-Host "[信息] 找到安装程序: $installerPath" -ForegroundColor Green

# 创建目标目录
Write-Host "[步骤 1] 创建目标目录..." -ForegroundColor Yellow
try {
    New-Item -ItemType Directory -Path $targetDir -Force | Out-Null
    Write-Host "[成功] 目录已创建: $targetDir" -ForegroundColor Green
} catch {
    Write-Host "[错误] 无法创建目录: $_" -ForegroundColor Red
    exit 1
}

# 复制安装程序
Write-Host "[步骤 2] 复制安装程序到目标目录..." -ForegroundColor Yellow
try {
    # 尝试复制，如果失败则提示用户手动操作
    Copy-Item -Path $installerPath -Destination $targetInstaller -Force -ErrorAction Stop
    Write-Host "[成功] 安装程序已复制到: $targetInstaller" -ForegroundColor Green
} catch {
    Write-Host "[警告] 复制失败，可能需要管理员权限" -ForegroundColor Yellow
    Write-Host "错误信息: $_" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "请尝试以下方法之一:" -ForegroundColor Cyan
    Write-Host "  1. 以管理员身份运行 PowerShell，然后重新执行此脚本" -ForegroundColor White
    Write-Host "  2. 手动复制文件: $installerPath -> $targetInstaller" -ForegroundColor White
    Write-Host ""
    $continue = Read-Host "是否继续安装? (y/n)"
    if ($continue -ne "y" -and $continue -ne "Y") {
        exit 1
    }
}

# 重要提示
Write-Host ""
Write-Host "========================================" -ForegroundColor Yellow
Write-Host "重要提示" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Yellow
Write-Host ""
Write-Host "Docker Desktop 的安装限制:" -ForegroundColor Cyan
Write-Host "  - Docker Desktop 程序文件会安装到: C:\Program Files\Docker" -ForegroundColor White
Write-Host "  - 这是默认位置，无法更改" -ForegroundColor White
Write-Host ""
Write-Host "但是，您可以配置 Docker 数据目录到 E 盘:" -ForegroundColor Cyan
Write-Host "  1. 安装完成后，打开 Docker Desktop" -ForegroundColor White
Write-Host "  2. 进入 Settings -> Resources -> Advanced" -ForegroundColor White
Write-Host "  3. 修改 'Disk image location' 到 E:\APP\Docker\data" -ForegroundColor White
Write-Host ""
Write-Host "或者使用符号链接将数据目录移动到 E 盘（需要管理员权限）" -ForegroundColor Cyan
Write-Host ""

# 询问是否现在安装
$install = Read-Host "是否现在运行安装程序? (y/n)"
if ($install -eq "y" -or $install -eq "Y") {
    Write-Host ""
    Write-Host "[步骤 3] 启动安装程序..." -ForegroundColor Yellow
    Write-Host "注意: 安装程序可能需要管理员权限" -ForegroundColor Yellow
    Write-Host ""
    
    # 如果文件在目标位置，使用目标位置的文件，否则使用原文件
    $installerToRun = if (Test-Path $targetInstaller) { $targetInstaller } else { $installerPath }
    
    try {
        # 尝试以管理员权限运行
        Start-Process -FilePath $installerToRun -Verb RunAs -Wait
        Write-Host "[成功] 安装程序已启动" -ForegroundColor Green
        Write-Host ""
        Write-Host "安装完成后，请:" -ForegroundColor Cyan
        Write-Host "  1. 重启计算机（如果需要）" -ForegroundColor White
        Write-Host "  2. 启动 Docker Desktop" -ForegroundColor White
        Write-Host "  3. 配置数据目录到 E:\APP\Docker\data" -ForegroundColor White
    } catch {
        Write-Host "[错误] 无法启动安装程序: $_" -ForegroundColor Red
        Write-Host ""
        Write-Host "请手动运行安装程序:" -ForegroundColor Yellow
        Write-Host "  $installerToRun" -ForegroundColor White
    }
} else {
    Write-Host ""
    Write-Host "安装程序位置: $targetInstaller" -ForegroundColor Cyan
    Write-Host "您可以稍后手动运行安装程序" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "安装助手完成" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

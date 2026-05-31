# Docker Desktop 安装脚本
# 目标路径: E:\APP\Docker

Write-Host "正在以管理员权限安装 Docker Desktop..." -ForegroundColor Green
Write-Host "安装路径: E:\APP\Docker" -ForegroundColor Yellow
Write-Host ""

# 检查是否以管理员身份运行
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $isAdmin) {
    Write-Host "需要管理员权限，正在请求提升权限..." -ForegroundColor Yellow
    Write-Host ""
    
    # 以管理员身份重新运行脚本
    $installerPath = "D:\Downloads\Docker Desktop Installer.exe"
    $installDir = "E:\APP\Docker"
    
    Start-Process -FilePath $installerPath -ArgumentList "install", "--accept-license", "--installation-dir=$installDir", "--quiet" -Verb RunAs -Wait
    
    Write-Host ""
    Write-Host "安装完成！" -ForegroundColor Green
    Write-Host "注意：安装完成后可能需要重启计算机才能使用 Docker Desktop" -ForegroundColor Yellow
} else {
    Write-Host "已获得管理员权限，开始安装..." -ForegroundColor Green
    
    $installerPath = "D:\Downloads\Docker Desktop Installer.exe"
    $installDir = "E:\APP\Docker"
    
    if (Test-Path $installerPath) {
        Write-Host "找到安装程序: $installerPath" -ForegroundColor Green
        Write-Host "开始安装到: $installDir" -ForegroundColor Yellow
        Write-Host ""
        
        # 确保目标目录存在
        if (-not (Test-Path $installDir)) {
            New-Item -ItemType Directory -Path $installDir -Force | Out-Null
        }
        
        # 运行安装程序
        & $installerPath install --accept-license --installation-dir=$installDir --quiet
        
        Write-Host ""
        Write-Host "安装完成！" -ForegroundColor Green
        Write-Host "注意：安装完成后可能需要重启计算机才能使用 Docker Desktop" -ForegroundColor Yellow
    } else {
        Write-Host "错误：找不到安装程序 $installerPath" -ForegroundColor Red
        Write-Host "请确认安装程序路径是否正确" -ForegroundColor Red
    }
}

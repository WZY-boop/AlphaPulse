#!/bin/bash
# AlphaPulse 压力测试快速启动脚本 (Linux/Mac)
# 使用方法: bash scripts/run_load_test.sh

echo "========================================"
echo "AlphaPulse 压力测试工具"
echo "========================================"
echo ""

# 检查 Locust 是否安装
if ! python3 -c "import locust" 2>/dev/null; then
    echo "[错误] Locust 未安装，正在安装..."
    pip3 install locust
    if [ $? -ne 0 ]; then
        echo "[错误] Locust 安装失败，请手动运行: pip3 install locust"
        exit 1
    fi
    echo "[成功] Locust 安装完成"
    echo ""
fi

# 检查 API 服务是否运行
echo "[检查] 正在检查 API 服务状态..."
if ! curl -s http://localhost:8081/health >/dev/null 2>&1; then
    echo "[警告] API 服务 (http://localhost:8081) 似乎未运行"
    echo "[提示] 请确保以下服务已启动:"
    echo "   - API Gateway (端口 8081)"
    echo "   - Python Engine (端口 8000)"
    echo "   - Java Backend (端口 8080)"
    echo "   - Redis (端口 6379)"
    echo "   - MySQL (端口 3306)"
    echo ""
    read -p "是否继续? (y/n): " continue
    if [ "$continue" != "y" ] && [ "$continue" != "Y" ]; then
        exit 1
    fi
else
    echo "[成功] API 服务运行正常"
    echo ""
fi

# 选择运行模式
echo "请选择运行模式:"
echo "  1. Web UI 模式 (推荐，可视化界面)"
echo "  2. 命令行模式 (快速测试)"
echo "  3. 自定义参数"
echo ""
read -p "请输入选项 (1/2/3): " mode

case $mode in
    1)
        echo ""
        echo "[启动] Web UI 模式"
        echo "[提示] 启动后访问 http://localhost:8089"
        echo ""
        locust -f scripts/load_test.py --host=http://localhost:8081
        ;;
    2)
        echo ""
        echo "[启动] 命令行模式 (50用户, 5用户/秒, 30秒)"
        echo ""
        locust -f scripts/load_test.py --host=http://localhost:8081 --headless -u 50 -r 5 -t 30s --html=load_test_report.html
        echo ""
        echo "[完成] 测试报告已保存到: load_test_report.html"
        ;;
    3)
        echo ""
        read -p "并发用户数 (默认 100): " users
        users=${users:-100}
        read -p "用户增长速率/秒 (默认 10): " rate
        rate=${rate:-10}
        read -p "测试时长/秒 (默认 60): " time
        time=${time:-60}
        echo ""
        echo "[启动] 自定义模式: $users 用户, $rate 用户/秒, ${time}秒"
        echo ""
        locust -f scripts/load_test.py --host=http://localhost:8081 --headless -u $users -r $rate -t ${time}s --html=load_test_report.html
        echo ""
        echo "[完成] 测试报告已保存到: load_test_report.html"
        ;;
    *)
        echo "[错误] 无效选项"
        exit 1
        ;;
esac

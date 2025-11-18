#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Prometheus指标服务器启动脚本
用于启动独立的指标暴露服务
"""

import time
import threading
from backened.monitoring.prometheus import metrics, add_test_data

def main():
    """启动Prometheus指标服务器"""
    print("="*50)
    print("播客系统 - Prometheus指标服务器")
    print("="*50)
    
    try:
        # 启动Prometheus指标HTTP服务器
        print("正在启动Prometheus指标服务器...")
        metrics.start_server(port=8000)
        
        # 添加一些测试数据
        print("正在添加测试数据...")
        add_test_data()
        
        print("\n✅ Prometheus指标服务器已成功启动！")
        print(f"📊 指标端点: http://localhost:8000/metrics")
        print(f"🔍 在浏览器中访问上述地址查看指标数据")
        print("\n提示：")
        print("- 确保Prometheus配置文件(prometheus.yml)中包含此目标")
        print("- 启动Docker Compose来运行Prometheus和Grafana:")
        print("  docker-compose up -d")
        print("\n按 Ctrl+C 停止服务器")
        print("-"*50)
        
        # 保持程序运行
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\n🛑 收到停止信号，正在关闭服务器...")
            print("指标服务器已停止")
            
    except Exception as e:
        print(f"❌ 启动指标服务器失败: {e}")
        print("请检查端口8000是否已被占用")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
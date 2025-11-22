#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
播客制作系统 API 服务器启动脚本
"""

import os
import sys
import subprocess
from pathlib import Path

# 确保项目根目录在系统路径中
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

def main():
    """启动API服务器"""
    print("="*60)
    print("🚀 启动播客制作系统 API 服务器")
    print("="*60)
    
    # 检查Python版本
    python_version = sys.version_info
    if python_version.major < 3 or (python_version.major == 3 and python_version.minor < 8):
        print("❌ 错误：需要Python 3.8或更高版本")
        print(f"当前版本：{python_version.major}.{python_version.minor}.{python_version.micro}")
        return
    
    print(f"✅ Python版本：{python_version.major}.{python_version.minor}.{python_version.micro}")
    
    # 检查依赖
    try:
        import fastapi
        import uvicorn
        import pydantic
        print("✅ 核心依赖已安装")
    except ImportError as e:
        print(f"❌ 缺少依赖：{e}")
        print("请运行以下命令安装依赖：")
        print("pip install fastapi uvicorn pydantic python-multipart")
        return
    
    # 检查环境变量文件
    env_file = os.path.join(project_root, ".env")
    if not os.path.exists(env_file):
        print("⚠️ 警告：未找到.env文件，请确保已配置必要的环境变量")
    else:
        print("✅ 环境变量文件已找到")
    
    # 设置工作目录
    os.chdir(project_root)
    print(f"✅ 工作目录：{project_root}")
    
    # 启动API服务器
    api_module = "backend.apps.api"
    print(f"🚀 启动API服务器：{api_module}")
    print("-"*60)
    print("API文档地址：http://localhost:5000/docs")
    print("健康检查：http://localhost:5000/health")
    print("-"*60)

    # 限制热重载监听目录，避免监听到data/output等大文件目录
    reload_dirs = [
        os.path.join(project_root, "backend")
    ]
    existing_reload_dirs = [d for d in reload_dirs if os.path.isdir(d)]
    if existing_reload_dirs:
        print(f"🔁 热重载目录：{', '.join(existing_reload_dirs)}")
    else:
        print("⚠️ 未找到可用的热重载目录，热重载将监听当前工作目录")
    
    try:
        # 使用uvicorn启动服务器
        cmd = [
            sys.executable, "-m", "uvicorn", 
            f"{api_module}:app",
            "--host", "0.0.0.0",
            "--port", "5000",
            "--reload"
        ]
        if existing_reload_dirs:
            for directory in existing_reload_dirs:
                cmd.extend(["--reload-dir", directory])
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\n👋 服务器已停止")
    except Exception as e:
        print(f"❌ 启动失败：{e}")

if __name__ == "__main__":
    main()
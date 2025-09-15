#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
启动MySQL数据可视化应用
"""

import os
import sys
import subprocess

def main():
    """启动Streamlit应用"""
    print("正在启动MySQL数据可视化应用...")
    
    # 获取当前脚本所在目录
    current_dir = os.path.dirname(os.path.abspath(__file__))
    app_path = os.path.join(current_dir, "mysql_visualization.py")
    
    # 启动Streamlit应用
    try:
        subprocess.run(["streamlit", "run", app_path], check=True)
    except subprocess.CalledProcessError as e:
        print(f"启动应用失败: {e}")
        print("请确保已安装streamlit: pip install streamlit")
    except FileNotFoundError:
        print("找不到streamlit命令，请确保已安装streamlit: pip install streamlit")

if __name__ == "__main__":
    main()
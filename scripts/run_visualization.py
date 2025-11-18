#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys
import subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

def main():
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    app_path = os.path.join(root_dir, "src", "podcast_maker", "ui", "mysql_visualization.py")
    try:
        subprocess.run(["streamlit", "run", app_path], check=True)
    except Exception as e:
        print(e)

if __name__ == "__main__":
    main()
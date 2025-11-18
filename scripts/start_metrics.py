#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys
import time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))
from podcast_maker.monitoring.prometheus import metrics, add_test_data

def main():
    print("正在启动Prometheus指标服务器...")
    try:
        metrics.start_server(port=8000)
        add_test_data()
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    exit(main())
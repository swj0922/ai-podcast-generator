#!/usr/bin/env python3
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

def main():
    import core.search as core_search
    import core.gen_text as core_gen
    import core.broadcast as core_brd
    import core.hot_topic as core_hot
    import monitoring.prometheus as prom
    import db.model_manager as mm
    import db.model_usage_tracker as mut
    print('imports_ok')

if __name__ == '__main__':
    main()
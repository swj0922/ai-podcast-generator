#!/usr/bin/env python3
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

def main():
    import podcast_maker.core.search as core_search
    import podcast_maker.core.gen_text as core_gen
    import podcast_maker.core.broadcast as core_brd
    import podcast_maker.core.hot_topic as core_hot
    import podcast_maker.monitoring.prometheus as prom
    import podcast_maker.db.model_manager as mm
    import podcast_maker.db.model_usage_tracker as mut
    print('imports_ok')

if __name__ == '__main__':
    main()
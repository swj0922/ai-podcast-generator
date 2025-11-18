#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))
from dotenv import load_dotenv
from podcast_maker.apps.pipeline import PodcastPipeline

def main():
    load_dotenv()
    pipeline = PodcastPipeline(language='english')
    result = pipeline.broadcast_pipeline(
        specific_topic="人工智能的最新发展",
        language='english'
    )
    print(result)

if __name__ == "__main__":
    main()
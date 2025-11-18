#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))
from podcast_maker.apps.chat import start_interactive_chat

if __name__ == "__main__":
    start_interactive_chat()
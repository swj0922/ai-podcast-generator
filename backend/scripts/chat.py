#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from apps.chat import start_interactive_chat

if __name__ == "__main__":
    start_interactive_chat()
#!/bin/bash
   cd /home/cat/Desktop/QianSai
   sudo /usr/bin/python3 /home/cat/Desktop/QianSai/main.py &
   # 等服务真正起来（模型加载完）再开浏览器，避免白屏
   until curl -s -o /dev/null http://127.0.0.1:5000/login; do sleep 1; done
   chromium http://127.0.0.1:5000
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
播客制作系统 FastAPI 后端主应用
提供播客生成、聊天交互和管理功能的API服务
"""
import os
import sys
from datetime import datetime

from fastapi import FastAPI
try:
    from dotenv import load_dotenv
except Exception:
    load_dotenv = None
from fastapi.middleware.cors import CORSMiddleware

# 添加项目根目录到系统路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

env_path = os.path.join(project_root, ".env")
if load_dotenv and os.path.exists(env_path):
    load_dotenv(env_path)

# 导入路由器
from backend.api.routers import chat, podcasts, scripts, audio, settings, database, upload
from backend.core.settings_manager import settings_manager

# 从settings_manager获取模型名称
ai_settings = settings_manager.get_ai_settings()
MODEL_NAME = ai_settings.get("model", "gemini-2.5-flash")

# 创建FastAPI应用
app = FastAPI(
    title="播客制作系统API",
    description="提供播客生成、聊天交互和管理功能的API服务",
    version="1.0.0"
)

# 配置CORS(跨源资源共享)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境中应该设置为具体的前端域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Access-Control-Allow-Origin", "Access-Control-Allow-Credentials"]
)
# 注册路由器
app.include_router(chat.router, tags=["聊天"])
app.include_router(podcasts.router, tags=["播客"])
app.include_router(scripts.router, tags=["脚本"])
app.include_router(audio.router, tags=["音频"])
app.include_router(settings.router, tags=["设置"])
app.include_router(database.router, tags=["数据库"])
app.include_router(upload.router, tags=["上传"])


@app.get("/")
async def root():
    """根路径,返回API信息"""
    return {
        "message": "播客制作系统API",
        "version": "1.0.0",
        "docs": "/docs",
        "model": MODEL_NAME
    }


@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


if __name__ == "__main__":
    import uvicorn
    # 启动FastAPI服务器
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=5000,
        reload=True,
        log_level="info"
    )

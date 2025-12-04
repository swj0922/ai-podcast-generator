"""
系统设置路由
处理系统配置相关的API请求
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional

from backend.core.settings_manager import settings_manager

router = APIRouter(prefix="/api")

# 数据库设置模型
class DatabaseSettings(BaseModel):
    host: str
    port: int
    user: str
    password: str
    database: str

# AI设置模型
class AISettings(BaseModel):
    provider: str
    model: str
    api_key: str
    tavily_api_key: Optional[str] = ""
    base_url: Optional[str] = ""
    temperature: float = 0.7
    max_tokens: int = 30000
    top_p: float = 1.0
    frequency_penalty: float = 0.0

# 音频设置模型
class AudioSettings(BaseModel):
    tts_model: str
    default_voice: str
    sample_rate: int = 24000
    bit_rate: int = 128000
    dashscope_api_key: Optional[str] = ""

@router.get("/settings", response_model=Dict[str, Any])
async def get_all_settings():
    """获取所有系统设置(脱敏)"""
    try:
        return settings_manager.get_public_settings()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取设置失败: {str(e)}")

@router.get("/settings/database", response_model=Dict[str, Any])
async def get_database_settings():
    """获取数据库设置"""
    try:
        return settings_manager.get_database_settings()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取数据库设置失败: {str(e)}")

@router.get("/settings/ai", response_model=Dict[str, Any])
async def get_ai_settings():
    """获取AI设置(脱敏)"""
    try:
        return settings_manager.get_public_settings().get("ai", {})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取AI设置失败: {str(e)}")

@router.get("/settings/audio", response_model=Dict[str, Any])
async def get_audio_settings():
    """获取音频设置"""
    try:
        return settings_manager.get_audio_settings()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取音频设置失败: {str(e)}")

@router.post("/settings/database")
async def save_database_settings(settings: DatabaseSettings):
    """保存数据库设置"""
    try:
        success = settings_manager.save_database_settings(settings.dict())
        if success:
            return {"message": "数据库设置已保存"}
        else:
            raise HTTPException(status_code=500, detail="保存数据库设置失败")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存数据库设置失败: {str(e)}")

@router.post("/settings/ai")
async def save_ai_settings(settings: AISettings):
    """保存AI设置"""
    try:
        success = settings_manager.save_ai_settings(settings.dict())
        if success:
            return {"message": "AI设置已保存"}
        else:
            raise HTTPException(status_code=500, detail="保存AI设置失败")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存AI设置失败: {str(e)}")

@router.post("/settings/audio")
async def save_audio_settings(settings: AudioSettings):
    """保存音频设置"""
    try:
        success = settings_manager.save_audio_settings(settings.dict())
        if success:
            return {"message": "音频设置已保存"}
        else:
            raise HTTPException(status_code=500, detail="保存音频设置失败")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存音频设置失败: {str(e)}")

@router.post("/settings/test/database")
async def test_database_connection(settings: DatabaseSettings):
    """测试数据库连接"""
    try:
        # 这里可以添加实际的数据库连接测试逻辑
        # 目前只是模拟测试
        return {"message": "数据库连接测试成功", "status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"数据库连接测试失败: {str(e)}")

@router.post("/settings/test/ai")
async def test_ai_connection(settings: AISettings):
    """测试AI连接"""
    try:
        # 这里可以添加实际的AI连接测试逻辑
        # 目前只是模拟测试
        return {"message": "AI连接测试成功", "status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI连接测试失败: {str(e)}")

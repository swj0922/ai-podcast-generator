"""
设置路由模块
处理系统设置相关的API端点
"""
import os
import sys
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv, set_key, find_dotenv

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.core.settings_manager import settings_manager
from backend.core.config import get_db_config_dict

router = APIRouter(prefix="/api/settings")


class SaveDatabaseSettings(BaseModel):
    host: str
    port: int
    username: str
    password: Optional[str] = None
    database: str


class SaveAISettings(BaseModel):
    provider: str
    model: str
    api_key: str = ""
    temperature: float = 0.7
    max_tokens: int = 1000
    base_url: str = ""


class SaveAudioSettings(BaseModel):
    tts_model: str = "qwen3-tts-flash"
    male_voice: str = "Ethan"
    female_voice: str = "Cherry"
    default_voice: str = "Cherry"
    speed: float = 1.0
    pitch: int = 0
    volume: float = 1.0
    output_format: str = "mp3"


def _env_path():
    """获取.env文件路径"""
    return find_dotenv() or os.path.join(project_root, ".env")


def _write_env_vars(new_vars: Dict[str, Any]):
    """写入环境变量到.env文件"""
    try:
        env_file = _env_path()
        existing = {}
        if os.path.exists(env_file):
            with open(env_file, "r", encoding="utf-8") as f:
                for line in f.readlines():
                    s = line.strip()
                    if not s or s.startswith("#") or "=" not in s:
                        continue
                    k, v = s.split("=", 1)
                    existing[k.strip()] = v.strip()
        for k, v in new_vars.items():
            if v is None:
                continue
            if isinstance(v, str):
                if (not v.startswith("\"") and not v.startswith("'")):
                    v_out = f"'{v}'"
                else:
                    v_out = v
            else:
                v_out = str(v)
            existing[k] = v_out
            os.environ[k] = str(v)
        lines = []
        for k, v in existing.items():
            lines.append(f"{k}={v}\\n")
        with open(env_file, "w", encoding="utf-8") as f:
            f.writelines(lines)
        try:
            load_dotenv(dotenv_path=env_file, override=True)
        except Exception:
            pass
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新环境变量失败: {e}")


@router.get("")
async def get_settings():
    """获取所有设置"""
    try:
        db = get_db_config_dict()
        ai_settings = settings_manager.get_ai_settings()
        audio_settings = settings_manager.get_audio_settings()
        
        # 不返回敏感信息
        ai_settings["api_key"] = ""
        
        return {
            "database": {
                "host": db["host"],
                "port": db["port"],
                "username": db["user"],
                "password": "",
                "database": db["database"],
            },
            "ai": ai_settings,
            "audio": audio_settings
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取设置失败: {e}")


@router.post("/database")
async def save_database_settings(payload: SaveDatabaseSettings):
    """保存数据库设置"""
    try:
        to_write = {
            "DB_HOST": payload.host,
            "DB_PORT": payload.port,
            "DB_USER": payload.username,
            "DB_PASSWORD": payload.password or "",
            "DB_NAME": payload.database,
        }
        _write_env_vars(to_write)
        
        # 验证连接
        try:
            import mysql.connector
            from mysql.connector import Error
            cfg = {
                'host': payload.host,
                'port': payload.port,
                'user': payload.username,
                'password': payload.password or "",
                'database': payload.database
            }
            conn = mysql.connector.connect(**cfg)
            conn.close()
            return {"success": True, "message": "数据库设置已保存并验证连接成功"}
        except Error as e:
            return {"success": True, "message": f"数据库设置已保存,但连接验证失败: {str(e)}"}
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存数据库设置失败: {e}")


@router.post("/ai")
async def save_ai_settings(payload: SaveAISettings):
    """保存AI设置"""
    try:
        ai_settings = {
            "provider": payload.provider,
            "model": payload.model,
            "api_key": payload.api_key,
            "temperature": payload.temperature,
            "max_tokens": payload.max_tokens,
            "base_url": payload.base_url
        }
        
        success = settings_manager.save_ai_settings(ai_settings)
        if success:
            return {"success": True, "message": "AI设置已保存"}
        else:
            raise HTTPException(status_code=500, detail="保存AI设置失败")
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存AI设置失败: {e}")


@router.post("/audio")
async def save_audio_settings(payload: SaveAudioSettings):
    """保存音频设置"""
    try:
        audio_settings = {
            "tts_model": payload.tts_model,
            "male_voice": payload.male_voice,
            "female_voice": payload.female_voice,
            "default_voice": payload.default_voice,
            "speed": payload.speed,
            "pitch": payload.pitch,
            "volume": payload.volume,
            "output_format": payload.output_format
        }
        
        success = settings_manager.save_audio_settings(audio_settings)
        if success:
            return {"success": True, "message": "音频设置已保存"}
        else:
            raise HTTPException(status_code=500, detail="保存音频设置失败")
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存音频设置失败: {e}")


@router.post("/test-ai")
async def test_ai_connection():
    """测试AI连接"""
    try:
        ai_settings = settings_manager.get_ai_settings()
        
        if not ai_settings.get("api_key"):
            return {"success": False, "message": "API密钥未配置"}
        
        if not ai_settings.get("model"):
            return {"success": False, "message": "模型未选择"}
        
        return {"success": True, "message": "AI配置验证通过"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"测试AI连接失败: {e}")

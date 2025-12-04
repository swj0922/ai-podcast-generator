"""
设置管理模块
负责管理系统配置，包括数据库、AI和音频设置
"""
import os
import json
import logging
from typing import Dict, Any, Optional
from pathlib import Path

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SettingsManager:
    """设置管理器类"""
    
    def __init__(self):
        """初始化设置管理器"""
        # 获取项目根目录
        self.project_root = Path(__file__).parent.parent.parent
        self.config_dir = self.project_root / "configs"
        self.settings_file = self.config_dir / "settings.json"
        
        # 确保配置目录存在
        self.config_dir.mkdir(exist_ok=True)
        
        # 初始化设置文件
        self._initialize_settings_file()
    
    def _initialize_settings_file(self):
        """初始化设置文件，如果不存在则创建默认设置"""
        if not self.settings_file.exists():
            default_settings = {
                "database": {
                    "host": "localhost",
                    "port": 5432,
                    "user": "postgres",
                    "password": "password",
                    "database": "podcast_db"
                },
                "ai": {
                    "provider": "gemini",
                    "model": "gemini-2.5-flash",
                    "temperature": 0.7,
                    "max_tokens": 30000,
                    "top_p": 1.0,
                    "frequency_penalty": 0.0,
                    "api_key": "",
                    "tavily_api_key": "",
                    "base_url": ""
                },
                "audio": {
                    "tts_model": "qwen3-tts-flash",
                    "default_voice": "Cherry",
                    "sample_rate": 24000,
                    "bit_rate": 128000,
                    "dashscope_api_key": ""
                }
            }
            
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(default_settings, f, indent=2, ensure_ascii=False)
            
            logger.info(f"已创建默认设置文件: {self.settings_file}")
    
    def get_all_settings(self) -> Dict[str, Any]:
        """获取所有设置(不做脱敏，用于内部使用)"""
        try:
            with open(self.settings_file, 'r', encoding='utf-8') as f:
                settings = json.load(f)
            return settings
        except Exception as e:
            logger.error(f"读取设置文件失败: {e}")
            return {}
    
    def get_database_settings(self) -> Dict[str, Any]:
        """获取数据库设置"""
        settings = self.get_all_settings()
        return settings.get("database", {})
    
    def get_ai_settings(self) -> Dict[str, Any]:
        """获取AI设置(内部使用，含真实密钥)"""
        settings = self.get_all_settings()
        return settings.get("ai", {})

    def get_public_settings(self) -> Dict[str, Any]:
        """获取脱敏后的设置(用于对外展示)"""
        settings = self.get_all_settings()
        try:
            s = json.loads(json.dumps(settings))
            api_key = s.get("ai", {}).get("api_key", "")
            if api_key and len(api_key) > 8:
                s["ai"]["api_key"] = api_key[:4] + "*" * (len(api_key) - 8) + api_key[-4:]
            else:
                s.get("ai", {}).update({"api_key": api_key})
            tavily_key = s.get("ai", {}).get("tavily_api_key", "")
            if tavily_key and len(tavily_key) > 8:
                s["ai"]["tavily_api_key"] = tavily_key[:4] + "*" * (len(tavily_key) - 8) + tavily_key[-4:]
            else:
                if "ai" in s:
                    s["ai"]["tavily_api_key"] = tavily_key

            ds_key = s.get("audio", {}).get("dashscope_api_key", "")
            if ds_key and len(ds_key) > 8:
                s["audio"]["dashscope_api_key"] = ds_key[:4] + "*" * (len(ds_key) - 8) + ds_key[-4:]
            else:
                if "audio" in s:
                    s["audio"]["dashscope_api_key"] = ds_key
            return s
        except Exception:
            return settings
    def get_audio_settings(self) -> Dict[str, Any]:
        """获取音频设置"""
        settings = self.get_all_settings()
        return settings.get("audio", {})

    def get_tts_config(self) -> Dict[str, Any]:
        """获取TTS配置(兼容旧代码)"""
        return self.get_audio_settings()

    def save_database_settings(self, db_settings: Dict[str, Any]) -> bool:
        """保存数据库设置"""
        try:
            settings = self.get_all_settings()
            settings["database"] = db_settings
            
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=2, ensure_ascii=False)
            
            logger.info("数据库设置已保存")
            return True
        except Exception as e:
            logger.error(f"保存数据库设置失败: {e}")
            return False
    
    def save_ai_settings(self, ai_settings: Dict[str, Any]) -> bool:
        """保存AI设置"""
        try:
            settings = self.get_all_settings()
            settings["ai"] = ai_settings
            
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=2, ensure_ascii=False)
            
            logger.info("AI设置已保存")
            return True
        except Exception as e:
            logger.error(f"保存AI设置失败: {e}")
            return False
    
    def save_audio_settings(self, audio_settings: Dict[str, Any]) -> bool:
        """保存音频设置"""
        try:
            settings = self.get_all_settings()
            settings["audio"] = audio_settings
            
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=2, ensure_ascii=False)
            
            logger.info("音频设置已保存")
            return True
        except Exception as e:
            logger.error(f"保存音频设置失败: {e}")
            return False

# 创建全局设置管理器实例
settings_manager = SettingsManager()

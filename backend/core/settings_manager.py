"""
配置管理模块，用于管理系统设置（AI、音频等）
"""
import os
import json
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv, set_key, find_dotenv

load_dotenv()

class SettingsManager:
    """系统设置管理器"""
    
    def __init__(self):
        """初始化设置管理器"""
        self.project_root = Path(__file__).parent.parent.parent
        self.settings_file = self.project_root / "configs" / "settings.json"
        self.env_file = find_dotenv() or (self.project_root / ".env")
        self._ensure_settings_file()
    
    def _ensure_settings_file(self):
        """确保设置文件存在"""
        if not self.settings_file.parent.exists():
            self.settings_file.parent.mkdir(parents=True, exist_ok=True)
        
        if not self.settings_file.exists():
            default_settings = {
                "ai": {
                    "provider": "qwen",
                    "model": "qwen3-max",
                    "api_key": "",
                    "temperature": 0.7,
                    "max_tokens": 1000,
                    "base_url": ""
                },
                "audio": {
                    "tts_model": "qwen3-tts-flash",
                    "male_voice": "Ethan",
                    "female_voice": "Cherry",
                    "default_voice": "Cherry",
                    "speed": 1.0,
                    "pitch": 0,
                    "volume": 1.0,
                    "output_format": "mp3"
                }
            }
            self._save_settings(default_settings)
    
    def _save_settings(self, settings: Dict[str, Any]):
        """保存设置到JSON文件"""
        with open(self.settings_file, 'w', encoding='utf-8') as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
    
    def _load_settings(self) -> Dict[str, Any]:
        """从JSON文件加载设置"""
        try:
            with open(self.settings_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}
    
    def get_all_settings(self) -> Dict[str, Any]:
        """获取所有设置"""
        settings = self._load_settings()
        # 隐藏敏感信息
        if "ai" in settings and "api_key" in settings["ai"]:
            settings["ai"]["api_key"] = ""  # 不返回API密钥
        return settings
    
    def get_ai_settings(self) -> Dict[str, Any]:
        """获取AI设置"""
        settings = self._load_settings()
        ai_settings = settings.get("ai", {})
        # 从环境变量获取API密钥（如果存在）
        if not ai_settings.get("api_key"):
            ai_settings["api_key"] = os.getenv("AI_API_KEY", "")
        return ai_settings
    
    def get_audio_settings(self) -> Dict[str, Any]:
        """获取音频设置"""
        settings = self._load_settings()
        audio = settings.get("audio", {
            "tts_model": "qwen3-tts-flash",
            "male_voice": "Ethan",
            "female_voice": "Cherry",
            "default_voice": "Cherry",
            "speed": 1.0,
            "pitch": 0,
            "volume": 1.0,
            "output_format": "mp3"
        })
        return audio
    
    def save_ai_settings(self, ai_settings: Dict[str, Any]) -> bool:
        """保存AI设置"""
        try:
            settings = self._load_settings()
            if "ai" not in settings:
                settings["ai"] = {}
            
            # 更新AI设置
            settings["ai"].update(ai_settings)
            
            # 如果有API密钥，同时保存到环境变量
            if ai_settings.get("api_key"):
                self._update_env_var("AI_API_KEY", ai_settings["api_key"])
                self._update_env_var("GEMINI_API_KEY", ai_settings["api_key"])
            
            # 更新模型名称到环境变量
            if ai_settings.get("model"):
                self._update_env_var("MODEL_NAME", ai_settings["model"])
            
            self._save_settings(settings)
            return True
        except Exception as e:
            print(f"保存AI设置失败: {e}")
            return False
    
    def save_audio_settings(self, audio_settings: Dict[str, Any]) -> bool:
        """保存音频设置"""
        try:
            settings = self._load_settings()
            if "audio" not in settings:
                settings["audio"] = {}
            
            # 更新音频设置
            settings["audio"].update(audio_settings)
            self._save_settings(settings)
            return True
        except Exception as e:
            print(f"保存音频设置失败: {e}")
            return False
    
    def _update_env_var(self, key: str, value: str):
        """更新环境变量到.env文件"""
        try:
            env_path = str(self.env_file)
            if os.path.exists(env_path):
                set_key(env_path, key, value)
            else:
                with open(env_path, 'w') as f:
                    f.write(f"{key}={value}\n")
        except Exception as e:
            print(f"更新环境变量失败 {key}: {e}")
    
    def get_tts_config(self) -> Dict[str, Any]:
        """获取TTS配置（用于语音合成）"""
        audio_settings = self.get_audio_settings()
        return {
            "model": audio_settings.get("tts_model", "qwen3-tts-flash"),
            "male_voice": audio_settings.get("male_voice", "Ethan"),
            "female_voice": audio_settings.get("female_voice", "Cherry"),
            "default_voice": audio_settings.get("default_voice", "Cherry"),
            "speed": audio_settings.get("speed", 1.0),
            "pitch": audio_settings.get("pitch", 0),
            "volume": audio_settings.get("volume", 1.0)
        }

# 创建全局实例
settings_manager = SettingsManager()




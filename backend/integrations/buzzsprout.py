import requests
import time
import os

# 从settings_manager获取Buzzsprout配置，移除环境变量依赖
from backend.core.settings_manager import settings_manager
def get_buzzsprout_config():
    """从settings_manager获取Buzzsprout配置"""
    buzzsprout_settings = settings_manager.get_settings().get("buzzsprout", {})
    return buzzsprout_settings.get("api_key", ""), buzzsprout_settings.get("podcast_id", "")

def upload_episode_to_buzzsprout(title, audio_file_path=os.path.join('output','audio','merged_broadcast.mp3')):
    # 动态获取配置，而不是在模块加载时获取
    api_key, podcast_id = get_buzzsprout_config()
    if not api_key or not podcast_id:
        return None
    base_url = f"https://www.buzzsprout.com/api/{podcast_id}" if podcast_id else ""
    url = f"{base_url}/episodes.json"
    if not os.path.exists(audio_file_path):
        return None
    file_size = os.path.getsize(audio_file_path)
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
        "Authorization": f"Token token={api_key}"
    }
    with open(audio_file_path, "rb") as audio_file:
        files = {
            "audio_file": (os.path.basename(audio_file_path), audio_file, "audio/mpeg")
        }
        data = {
            "title": title,
        }
        response = requests.post(
            url,
            data=data,
            files=files,
            headers=headers
        )
    if response.status_code == 201:
        return response.json()
    else:
        return None



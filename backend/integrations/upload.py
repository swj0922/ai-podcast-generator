import requests
import time
import os

API_KEY = os.getenv("BUZZSPROUT_API_KEY")
PODCAST_ID = os.getenv("BUZZSPROUT_PODCAST_ID")
BASE_URL = f"https://www.buzzsprout.com/api/{PODCAST_ID}" if PODCAST_ID else ""

def upload_episode_to_buzzsprout(title, audio_file_path=os.path.join('data','output','audio','merged_broadcast.mp3')):
    if not API_KEY or not PODCAST_ID:
        return None
    url = f"{BASE_URL}/episodes.json"
    if not os.path.exists(audio_file_path):
        return None
    file_size = os.path.getsize(audio_file_path)
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
        "Authorization": f"Token token={API_KEY}"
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
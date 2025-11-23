import os
import base64
import threading
import time
import re
import wave
import logging
from datetime import datetime
from typing import Optional, Dict, Any
import dashscope
from dashscope.audio.qwen_tts_realtime import QwenTtsRealtime, QwenTtsRealtimeCallback, AudioFormat
from dotenv import load_dotenv

load_dotenv()

class RateLimiter:
    def __init__(self, max_requests_per_minute=10):
        self.max_requests = max_requests_per_minute
        self.requests = []
        self.lock = threading.Lock()
    
    def wait_if_needed(self):
        with self.lock:
            current_time = time.time()
            self.requests = [req_time for req_time in self.requests if current_time - req_time < 60]
            if len(self.requests) >= self.max_requests:
                oldest_request = min(self.requests)
                wait_time = 60 - (current_time - oldest_request) + 0.1
                if wait_time > 0:
                    time.sleep(wait_time)
                    current_time = time.time()
                    self.requests = [req_time for req_time in self.requests if current_time - req_time < 60]
            self.requests.append(current_time)

rate_limiter = RateLimiter(max_requests_per_minute=10)

qwen_tts_realtime: Optional[QwenTtsRealtime] = None

DO_VIDEO_TEST = False

def init_dashscope_api_key():
    load_dotenv()
    if 'DASHSCOPE_API_KEY' in os.environ:
        dashscope.api_key = os.environ['DASHSCOPE_API_KEY']
    else:
        raise RuntimeError('Missing DASHSCOPE_API_KEY')

class MyCallback(QwenTtsRealtimeCallback):
    def __init__(self, output_filename='result_24k.pcm'):
        self.complete_event = threading.Event()
        self.output_filename = output_filename
        self.file = open(output_filename, 'wb')
    def on_open(self) -> None:
        pass
    def on_close(self, close_status_code, close_msg) -> None:
        self.file.close()
    def on_event(self, message: str) -> None:
        try:
            global qwen_tts_realtime
            import json
            response = json.loads(message) if isinstance(message, str) else message
            type = response['type']
            if 'session.created' == type:
                pass
            if 'response.audio.delta' == type:
                recv_audio_b64 = response['delta']
                self.file.write(base64.b64decode(recv_audio_b64))
            if 'response.done' == type:
                pass
            if 'session.finished' == type:
                self.complete_event.set()
        except Exception as e:
            return
    def wait_for_finished(self):
        self.complete_event.wait()

def parse_broadcast_content(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        pattern = r'(男生|女生)：(.+?)(?=(?:男生|女生)：|$)'
        matches = re.findall(pattern, content, re.DOTALL)
        dialogue_segments = []
        for speaker, text in matches:
            cleaned_text = re.sub(r'\s+', ' ', text.strip())
            if cleaned_text:
                dialogue_segments.append((speaker, cleaned_text))
        return dialogue_segments
    except Exception as e:
        raise e

def text_to_speech(text, voice_name=None, output_filename=None, model=None):
    """
    文本转语音
    
    Args:
        text: 要转换的文本
        voice_name: 音色名称，如果为None则使用配置的默认音色
        output_filename: 输出文件名
        model: TTS模型，如果为None则使用配置的默认模型
    """
    from backend.core.settings_manager import settings_manager
    
    rate_limiter.wait_if_needed()
    init_dashscope_api_key()
    
    # 如果未指定，从配置读取
    if voice_name is None or model is None:
        tts_config = settings_manager.get_tts_config()
        if voice_name is None:
            voice_name = tts_config.get('default_voice', 'Cherry')
        if model is None:
            model = tts_config.get('model', 'qwen3-tts-flash')
    
    callback = MyCallback(output_filename)
    try:
        qwen_tts_realtime = QwenTtsRealtime(
            model=model,
            callback=callback,
        )
        qwen_tts_realtime.connect()
        qwen_tts_realtime.update_session(
            voice=voice_name,
            response_format=AudioFormat.PCM_24000HZ_MONO_16BIT,
            mode='server_commit'
        )
        qwen_tts_realtime.append_text(text)
        qwen_tts_realtime.finish()
        callback.wait_for_finished()
        return output_filename
    except Exception as e:
        raise e

def text_file_to_speech(text_file_path, voice_name='Cherry', output_dir=os.path.join('data','output','audio')):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    ts = time.strftime("%Y%m%d_%H%M%S")
    output_filename = os.path.join(output_dir, f"{ts}_merged_broadcast.pcm")
    with open(text_file_path, 'r', encoding='utf-8') as f:
        text = f.read()
    return text_to_speech(text, voice_name, output_filename)

def merge_audio_files(audio_files, output_filename):
    try:
        with open(output_filename, 'wb') as outfile:
            for audio_file in audio_files:
                if os.path.exists(audio_file):
                    with open(audio_file, 'rb') as infile:
                        outfile.write(infile.read())
        return output_filename
    except Exception as e:
        raise e

def process_broadcast_to_speech(broadcast_file_path, output_dir=os.path.join('data','output','audio')):
    """
    处理播客脚本，将其转换为语音
    会自动从配置中读取男生和女生的音色设置
    """
    from backend.core.settings_manager import settings_manager
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    try:
        # 获取音色配置
        tts_config = settings_manager.get_tts_config()
        male_voice = tts_config.get('male_voice', 'Ethan')
        female_voice = tts_config.get('female_voice', 'Cherry')
        tts_model = tts_config.get('model', 'qwen-tts-flash')
        
        dialogue_segments = parse_broadcast_content(broadcast_file_path)
        audio_files = []
        for i, (speaker, text) in enumerate(dialogue_segments):
            if speaker == '男生':
                voice_name = male_voice
            elif speaker == '女生':
                voice_name = female_voice
            else:
                voice_name = female_voice  # 默认使用女生音色
            
            output_filename = os.path.join(output_dir, f'{speaker}_{i+1:03d}.pcm')
            try:
                text_to_speech(text, voice_name, output_filename, model=tts_model)
                audio_files.append(output_filename)
            except Exception as e:
                continue
        if audio_files:
            final_output = os.path.join(output_dir, 'merged_broadcast.pcm')
            merge_audio_files(audio_files, final_output)
            return final_output
        else:
            return None
    except Exception as e:
        raise e

def script_to_final_audio(script_path, voice_name=None):
    """
    将脚本文件转换为最终音频
    
    Args:
        script_path: 脚本文件路径
        voice_name: 音色名称，如果为None则使用配置的默认音色
    """
    from backend.tts.voice import text_file_to_speech
    from backend.audio.pcmtomp3 import pcm_to_wav
    from backend.core.settings_manager import settings_manager
    
    # 如果未指定音色，从配置读取
    if voice_name is None:
        tts_config = settings_manager.get_tts_config()
        voice_name = tts_config.get('default_voice', 'Cherry')
    
    pcm_path = text_file_to_speech(script_path, voice_name=voice_name)
    if not os.path.isabs(pcm_path):
        pcm_path = os.path.abspath(pcm_path)
    wav_path = pcm_path.replace('.pcm', '.wav')
    try:
        pcm_to_wav(pcm_path, wav_path, sample_rate=24000, bit_depth=16, channels=1)
        final_audio = wav_path
    except Exception:
        final_audio = pcm_path
    if not os.path.isabs(script_path):
        script_path = os.path.abspath(script_path)
    return final_audio, script_path

if __name__ == '__main__':
    os.makedirs('logs', exist_ok=True)
    broadcast_files = ['broadcast_text.txt', 'broadcast_script.txt']
    broadcast_file_path = None
    for file_name in broadcast_files:
        if os.path.exists(file_name):
            broadcast_file_path = file_name
            break
    if not broadcast_file_path:
        broadcast_files_found = [f for f in os.listdir('.') if f.startswith('broadcast') and f.endswith('.txt')]
        if broadcast_files_found:
            broadcast_file_path = sorted(broadcast_files_found)[-1]
    if broadcast_file_path:
        try:
            final_audio = process_broadcast_to_speech(broadcast_file_path)
            if final_audio:
                pass
            else:
                pass
        except Exception as e:
            pass
    else:
        pass
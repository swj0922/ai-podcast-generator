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

# 加载环境变量
load_dotenv()

class RateLimiter:
    """API限流器，每分钟最多允许指定次数的请求"""
    def __init__(self, max_requests_per_minute=10):
        self.max_requests = max_requests_per_minute
        self.requests = []  # 存储请求时间戳
        self.lock = threading.Lock()
    
    def wait_if_needed(self):
        """如果需要，等待直到可以发送请求"""
        with self.lock:
            current_time = time.time()
            
            # 清理超过1分钟的旧请求记录
            self.requests = [req_time for req_time in self.requests if current_time - req_time < 60]
            
            # 如果当前请求数已达到限制
            if len(self.requests) >= self.max_requests:
                # 计算需要等待的时间（直到最早的请求超过1分钟）
                oldest_request = min(self.requests)
                wait_time = 60 - (current_time - oldest_request) + 0.1  # 多等0.1秒确保安全
                
                if wait_time > 0:
                    print(f'API限流：已达到每分钟{self.max_requests}次请求限制，等待{wait_time:.1f}秒...')
                    time.sleep(wait_time)
                    current_time = time.time()
                    # 重新清理请求记录
                    self.requests = [req_time for req_time in self.requests if current_time - req_time < 60]
            
            # 记录当前请求时间
            self.requests.append(current_time)
            print(f'当前请求计数：{len(self.requests)}/{self.max_requests}')


# 全局限流器实例
rate_limiter = RateLimiter(max_requests_per_minute=10)

qwen_tts_realtime: Optional[QwenTtsRealtime] = None

DO_VIDEO_TEST = False

def init_dashscope_api_key():
    """
        Set your DashScope API-key. More information:
        https://github.com/aliyun/alibabacloud-bailian-speech-demo/blob/master/PREREQUISITES.md
    """

    # 重新加载环境变量以确保获取最新值
    load_dotenv()
    
    if 'DASHSCOPE_API_KEY' in os.environ:
        dashscope.api_key = os.environ['DASHSCOPE_API_KEY']
    else:
        dashscope.api_key = 'sk-1ef165b563f646a482c2a0b589fa9b09'  # set API-key manually



class MyCallback(QwenTtsRealtimeCallback):
    def __init__(self, output_filename='result_24k.pcm'):
        # 初始化一个线程事件 complete_event ，用于同步等待语音合成完成
        self.complete_event = threading.Event()
        self.output_filename = output_filename
        self.file = open(output_filename, 'wb')

    # 当WebSocket连接建立时调用
    def on_open(self) -> None:
        print('connection opened, init player')
    # 当WebSocket连接关闭时调用
    def on_close(self, close_status_code, close_msg) -> None:
        self.file.close()
        print('connection closed')
    # 处理各种TTS事件消息
    def on_event(self, message: str) -> None:
        try:
            global qwen_tts_realtime
            import json
            response = json.loads(message) if isinstance(message, str) else message
            type = response['type']
            if 'session.created' == type:
                print('start session: {}'.format(response['session']['id']))
            if 'response.audio.delta' == type:
                recv_audio_b64 = response['delta']
                self.file.write(base64.b64decode(recv_audio_b64))
            if 'response.done' == type:
                if qwen_tts_realtime:
                    print(f'response {qwen_tts_realtime.get_last_response_id()} done')
                else:
                    print('response done')
            if 'session.finished' == type:
                print('session finished')
                # 结束线程阻塞，允许主程序继续执行
                self.complete_event.set()
        except Exception as e:
            print('[Error] {}'.format(e))
            return

    def wait_for_finished(self):
        # 阻塞等待直到 complete_event 被 set，即 self.complete_event.set()
        self.complete_event.wait()


def parse_broadcast_content(file_path):
    """解析broadcast_result.txt文件，提取男生和女生的对话内容"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 使用正则表达式匹配男生和女生的对话
        pattern = r'(男生|女生)：(.+?)(?=(?:男生|女生)：|$)'
        matches = re.findall(pattern, content, re.DOTALL)
        
        dialogue_segments = []
        for speaker, text in matches:
            # 清理文本，去除多余的空白字符
            cleaned_text = re.sub(r'\s+', ' ', text.strip())
            if cleaned_text:
                dialogue_segments.append((speaker, cleaned_text))
        
        return dialogue_segments
        
    except Exception as e:
        raise e


def text_to_speech(text, voice_name, output_filename):
    """将文本转换为语音文件"""
    # 在发送请求前检查限流
    rate_limiter.wait_if_needed()
    
    init_dashscope_api_key()
    
    callback = MyCallback(output_filename)
    
    try:
        qwen_tts_realtime = QwenTtsRealtime(
            model='qwen-tts-realtime',
            callback=callback,
        )

        qwen_tts_realtime.connect()
        
        qwen_tts_realtime.update_session(
            voice=voice_name,
            response_format=AudioFormat.PCM_24000HZ_MONO_16BIT,
            mode='server_commit'
        )
        
        print(f'Converting text to speech with voice {voice_name}: {text[:50]}...')
        
        qwen_tts_realtime.append_text(text)
        # finish input text stream, server will synthesis all text in buffer and close the connection
        qwen_tts_realtime.finish()
        print('文本上传完毕，等待语音合成')
        callback.wait_for_finished()
        
        print(f'Audio saved to: {output_filename}')
        return output_filename
        
    except Exception as e:
        raise e


def merge_audio_files(audio_files, output_filename):
    """合并多个PCM音频文件"""
    try:
        with open(output_filename, 'wb') as outfile:
            for audio_file in audio_files:
                if os.path.exists(audio_file):
                    with open(audio_file, 'rb') as infile:
                        outfile.write(infile.read())
                    print(f'Merged: {audio_file}')
                else:
                    print(f'Warning: Audio file not found: {audio_file}')
        
        print(f'All audio files merged into: {output_filename}')
        return output_filename
        
    except Exception as e:
        raise e


def process_broadcast_to_speech(broadcast_file_path, output_dir='audio_output'):
    """处理broadcast文件，将对话转换为语音并合并"""
    # 创建输出目录
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    
    try:
        # 解析对话内容
        dialogue_segments = parse_broadcast_content(broadcast_file_path)
        print(f'Found {len(dialogue_segments)} dialogue segments')
        
        audio_files = []
        
        # 为每个对话段生成语音文件
        for i, (speaker, text) in enumerate(dialogue_segments):
            # 根据说话者选择声音
            if speaker == '男生':
                voice_name = 'Ethan'
            elif speaker == '女生':
                voice_name = 'Cherry'
            else:
                voice_name = 'Ethan'  # 默认声音
            
            # 生成输出文件名
            output_filename = os.path.join(output_dir, f'{speaker}_{i+1:03d}.pcm')
            
            
            # 转换文本为语音
            try:
                text_to_speech(text, voice_name, output_filename)
                audio_files.append(output_filename)

            except Exception as e:
                print(f'Error converting segment {i+1}: {e}')
                continue
        
        # 合并所有音频文件
        if audio_files:
            final_output = os.path.join(output_dir, 'merged_broadcast.pcm')
            merge_audio_files(audio_files, final_output)

            return final_output
        else:
            print('No audio files were generated')
            return None
            
    except Exception as e:
        raise e


if __name__ == '__main__':
    # 确保日志目录存在
    os.makedirs('logs', exist_ok=True)
    
    # 查找播客文本文件
    broadcast_files = ['broadcast_text.txt', 'broadcast_script.txt']  
    broadcast_file_path = None
    
    for file_name in broadcast_files:
        if os.path.exists(file_name):
            broadcast_file_path = file_name
            break
    
    # 如果没有找到，查找以broadcast开头的txt文件
    if not broadcast_file_path:
        broadcast_files_found = [f for f in os.listdir('.') if f.startswith('broadcast') and f.endswith('.txt')]
        if broadcast_files_found:
            broadcast_file_path = sorted(broadcast_files_found)[-1]  # 使用最新的
    
    if broadcast_file_path:
        print(f'找到播客文件: {broadcast_file_path}')
        print('正在处理播客文件...')
        
        try:
            final_audio = process_broadcast_to_speech(broadcast_file_path)
            if final_audio:
                print(f'成功生成合并音频: {final_audio}')
            else:
                print('音频生成失败')
        except Exception as e:
            print(f'处理播客文件错误: {e}')
    else:
        print('未找到播客文本文件')
        print('请确保存在 broadcast_text.txt 或以 broadcast 开头的 txt 文件')
    
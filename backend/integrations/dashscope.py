import os
import base64
import threading
import time
import logging
import dashscope
from dashscope.audio.qwen_tts_realtime import QwenTtsRealtime, QwenTtsRealtimeCallback
from dashscope.audio.qwen_tts import SpeechSynthesizer

# 配置日志
logger = logging.getLogger(__name__)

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

def init_dashscope_api_key():
    # 从settings_manager获取API密钥，移除环境变量依赖
    try:
        from backend.core.settings_manager import settings_manager
        ai_key = settings_manager.get_ai_settings().get('api_key', '').strip()
        if ai_key:
            key = ai_key
        else:
            raise RuntimeError('Missing API key in settings_manager')
    except Exception as e:
        raise RuntimeError(f'Failed to get API key from settings_manager: {str(e)}')
    
    if key:
        dashscope.api_key = key
    else:
        raise RuntimeError('Missing DASHSCOPE_API_KEY')

class MyCallback(QwenTtsRealtimeCallback):
    def __init__(self, output_filename='result_24k.pcm'):
        self.complete_event = threading.Event()
        self.output_filename = output_filename
        self.file = None
        self.error_occurred = False
        self.error_message = None
        self.audio_received = False
        self.bytes_written = 0
        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(output_filename) if os.path.dirname(output_filename) else '.', exist_ok=True)
            self.file = open(output_filename, 'wb')
            logging.info(f"TTS回调初始化，输出文件: {output_filename}")
        except Exception as e:
            logging.error(f"打开输出文件失败: {e}")
            self.error_occurred = True
            self.error_message = str(e)
    
    def on_open(self) -> None:
        logging.info("TTS WebSocket连接已打开")
    
    def on_close(self, close_status_code, close_msg) -> None:
        logging.info(f"TTS WebSocket连接已关闭，状态码: {close_status_code}, 消息: {close_msg}")
        if self.file:
            try:
                self.file.flush()
                self.file.close()
                logging.info(f"输出文件已关闭，共写入 {self.bytes_written} 字节")
            except Exception as e:
                logging.error(f"关闭文件时出错: {e}")
    
    def on_event(self, message: str) -> None:
        try:
            global qwen_tts_realtime
            import json
            # 处理消息可能是字符串或字典
            if isinstance(message, str):
                response = json.loads(message)
            else:
                response = message
            
            event_type = response.get('type', '')
            
            logging.info(f"收到TTS事件: {event_type}")
            
            if event_type == 'session.created':
                session_id = response.get('session', {}).get('id', 'unknown')
                logging.info(f"TTS会话已创建，会话ID: {session_id}")
            elif event_type == 'response.audio.delta':
                # 接收音频数据块
                if 'delta' in response:
                    recv_audio_b64 = response['delta']
                    if recv_audio_b64:
                        try:
                            audio_data = base64.b64decode(recv_audio_b64)
                            if self.file and not self.file.closed:
                                self.file.write(audio_data)
                                self.bytes_written += len(audio_data)
                                self.audio_received = True
                                logging.info(f"收到音频数据块，大小: {len(audio_data)} 字节，累计: {self.bytes_written} 字节")
                            else:
                                logging.error("文件未打开或已关闭，无法写入音频数据")
                        except Exception as e:
                            logging.error(f"解码音频数据失败: {e}")
                    else:
                        logging.warning("收到空的音频数据块")
                else:
                    logging.warning("response.audio.delta 事件中缺少 delta 字段")
            elif event_type == 'response.audio.done':
                # 音频数据接收完成
                logging.info("音频数据接收完成")
            elif event_type == 'response.done':
                logging.info("TTS响应完成")
            elif event_type == 'session.finished':
                logging.info("TTS会话已结束")
                self.complete_event.set()
            elif 'error' in event_type.lower() or 'error' in response:
                # 处理错误事件
                error_info = response.get('error', response)
                self.error_occurred = True
                self.error_message = str(error_info)
                logging.error(f"TTS错误事件: {error_info}")
                self.complete_event.set()  # 即使出错也要设置事件，避免无限等待
            else:
                # 记录未知事件类型，便于调试
                logging.debug(f"收到未知事件类型: {event_type}, 完整响应: {response}")
        except json.JSONDecodeError as e:
            logging.error(f"解析TTS事件JSON失败: {e}, 原始消息: {message}")
            self.error_occurred = True
            self.error_message = f"JSON解析失败: {str(e)}"
            self.complete_event.set()
        except Exception as e:
            logging.error(f"处理TTS事件时出错: {e}", exc_info=True)
            self.error_occurred = True
            self.error_message = str(e)
            self.complete_event.set()  # 即使出错也要设置事件，避免无限等待
    
    def wait_for_finished(self, timeout=90):
        """等待TTS完成，带超时机制"""
        if not self.complete_event.wait(timeout=timeout):
            logging.error(f"TTS等待超时（{timeout}秒）")
            self.error_occurred = True
            self.error_message = f"TTS等待超时（{timeout}秒）"
            return False
        return True

def text_to_speech(text, voice_name=None, output_filename=None, model=None):
    """
    文本转语音 - 使用非流式HTTP API
    
    Args:
        text: 要转换的文本
        voice_name: 音色名称，如果为None则使用配置的默认音色
        output_filename: 输出文件名
        model: TTS模型，如果为None则使用配置的默认模型
    """
    from backend.core.settings_manager import settings_manager
    
    if not text or not text.strip():
        raise ValueError("文本内容不能为空")
    
    if not output_filename:
        raise ValueError("输出文件名不能为空")
    
    rate_limiter.wait_if_needed()
    init_dashscope_api_key()
    
    # 如果未指定，从配置读取
    if voice_name is None or model is None:
        tts_config = settings_manager.get_tts_config()
        if voice_name is None:
            voice_name = tts_config.get('default_voice', 'Cherry')
        if model is None:
            model = tts_config.get('model', 'qwen3-tts-flash')
    
    logging.info(f"开始TTS转换（非流式）: 模型={model}, 音色={voice_name}, 文本长度={len(text)}")
    
    # 确保输出目录存在
    output_dir = os.path.dirname(output_filename) if os.path.dirname(output_filename) else '.'
    os.makedirs(output_dir, exist_ok=True)
    
    try:
        # 设置API基础URL（北京地域）
        # 如果使用新加坡地域，需要设置为：https://dashscope-intl.aliyuncs.com/api/v1
        dashscope.base_http_api_url = 'https://dashscope.aliyuncs.com/api/v1'
        
        # 检测语言类型
        language_type = "Chinese" if any('\u4e00' <= char <= '\u9fff' for char in text) else "English"
        if language_type == "Chinese":
            logging.info("检测到中文文本，设置 language_type=Chinese")
        
        # 调用非流式TTS API - 使用 SpeechSynthesizer
        logging.info(f"调用 SpeechSynthesizer.call API...")
        response = SpeechSynthesizer.call(
            model=model,
            api_key=dashscope.api_key,
            text=text,
            voice=voice_name,
            language_type=language_type
        )
        
        # 记录响应信息用于调试
        logging.info(f"TTS API响应状态: {getattr(response, 'status_code', 'N/A')}")
        logging.debug(f"TTS API响应对象类型: {type(response)}")
        
        # 检查响应状态
        if hasattr(response, 'status_code') and response.status_code != 200:
            error_msg = f"TTS API调用失败，状态码: {response.status_code}"
            if hasattr(response, 'message'):
                error_msg += f", 消息: {response.message}"
            logging.error(error_msg)
            raise RuntimeError(error_msg)
        
        # 获取音频数据 - SpeechSynthesizer 的响应格式
        # 响应格式: output.audio.url 或 output.audio.data
        audio_data = None
        
        if hasattr(response, 'output'):
            output = response.output
            logging.debug(f"response.output 类型: {type(output)}")
            
            # 获取 audio 对象（可能是字典或对象）
            # 根据日志，响应格式是: output.audio.url
            audio_obj = None
            try:
                if isinstance(output, dict):
                    audio_obj = output.get('audio')
                elif hasattr(output, 'audio'):
                    audio_obj = output.audio
                elif hasattr(output, 'get'):
                    # 如果支持字典式访问
                    audio_obj = output.get('audio')
            except Exception as e:
                logging.debug(f"获取 audio 对象时出错: {e}")
            
            if audio_obj:
                logging.debug(f"audio 对象类型: {type(audio_obj)}")
                logging.debug(f"audio 对象内容: {audio_obj}")
                
                # 方式1: 从 audio.url 下载（最常见的情况）
                audio_url = None
                try:
                    if isinstance(audio_obj, dict):
                        audio_url = audio_obj.get('url') or audio_obj.get('audio_url')
                    elif hasattr(audio_obj, 'url'):
                        audio_url = audio_obj.url
                    elif hasattr(audio_obj, 'audio_url'):
                        audio_url = audio_obj.audio_url
                    elif hasattr(audio_obj, 'get'):
                        # 如果支持字典式访问
                        audio_url = audio_obj.get('url') or audio_obj.get('audio_url')
                    
                    # 如果 audio_obj 是对象，尝试通过 __dict__ 访问
                    if not audio_url and hasattr(audio_obj, '__dict__'):
                        try:
                            audio_dict = audio_obj.__dict__
                            audio_url = audio_dict.get('url') if isinstance(audio_dict, dict) else None
                        except:
                            pass
                except Exception as e:
                    logging.debug(f"获取 audio_url 时出错: {e}")
                
                if audio_url:
                    try:
                        import requests
                        logging.info(f"从URL下载音频: {audio_url}")
                        audio_response = requests.get(audio_url, timeout=30)
                        if audio_response.status_code == 200:
                            audio_data = audio_response.content
                            logging.info(f"从URL下载音频成功，大小: {len(audio_data)} 字节")
                        else:
                            logging.error(f"下载音频失败，状态码: {audio_response.status_code}")
                    except Exception as e:
                        logging.error(f"从URL下载音频时出错: {e}")
                
                # 方式2: 从 audio.data 获取（base64编码）
                if not audio_data:
                    audio_data_str = None
                    if isinstance(audio_obj, dict):
                        audio_data_str = audio_obj.get('data')
                    elif hasattr(audio_obj, 'data'):
                        audio_data_str = audio_obj.data
                    
                    if audio_data_str and isinstance(audio_data_str, str) and audio_data_str.strip():
                        try:
                            audio_data = base64.b64decode(audio_data_str)
                            logging.info(f"从 audio.data 获取音频数据（base64），大小: {len(audio_data)} 字节")
                        except Exception as e:
                            logging.warning(f"解码 base64 音频数据失败: {e}")
            
            # 方式3: 如果 output 直接包含 audio 字段（字符串格式）
            if not audio_data:
                if isinstance(output, dict):
                    if 'audio' in output and isinstance(output['audio'], str) and output['audio'].strip():
                        try:
                            audio_data = base64.b64decode(output['audio'])
                            logging.info(f"从字典的 audio 字段获取音频数据（base64），大小: {len(audio_data)} 字节")
                        except Exception as e:
                            logging.warning(f"解码字典中的 base64 音频数据失败: {e}")
                    elif 'audio_url' in output and output['audio_url']:
                        try:
                            import requests
                            logging.info(f"从字典的URL下载音频: {output['audio_url']}")
                            audio_response = requests.get(output['audio_url'], timeout=30)
                            if audio_response.status_code == 200:
                                audio_data = audio_response.content
                                logging.info(f"从字典URL下载音频成功，大小: {len(audio_data)} 字节")
                        except Exception as e:
                            logging.error(f"从字典URL下载音频时出错: {e}")
                elif hasattr(output, 'audio') and isinstance(output.audio, str) and output.audio.strip():
                    try:
                        audio_data = base64.b64decode(output.audio)
                        logging.info(f"从 response.output.audio 获取音频数据（base64），大小: {len(audio_data)} 字节")
                    except Exception as e:
                        logging.warning(f"解码 base64 音频数据失败: {e}")
                elif hasattr(output, 'audio_url') and output.audio_url:
                    try:
                        import requests
                        logging.info(f"从URL下载音频: {output.audio_url}")
                        audio_response = requests.get(output.audio_url, timeout=30)
                        if audio_response.status_code == 200:
                            audio_data = audio_response.content
                            logging.info(f"从URL下载音频成功，大小: {len(audio_data)} 字节")
                    except Exception as e:
                        logging.error(f"下载音频时出错: {e}")
            
            # 方式4: 如果 output 直接是字节数据
            if not audio_data and isinstance(output, bytes):
                audio_data = output
                logging.info(f"response.output 直接是字节数据，大小: {len(audio_data)} 字节")
        
        # 方式2: 如果 response.output 直接是字节数据
        if not audio_data and hasattr(response, 'output') and isinstance(response.output, bytes):
            audio_data = response.output
            logging.info(f"response.output 直接是字节数据，大小: {len(audio_data)} 字节")
        
        # 方式3: 尝试从响应对象本身获取
        if not audio_data:
            try:
                # 尝试将响应转换为字典或查看其属性
                response_attrs = dir(response)
                logging.debug(f"响应对象属性: {response_attrs}")
                
                # 查找可能的音频字段
                for attr_name in ['audio', 'audio_data', 'data', 'content', 'output']:
                    if hasattr(response, attr_name):
                        attr_value = getattr(response, attr_name)
                        if attr_value:
                            try:
                                if isinstance(attr_value, str):
                                    # 尝试base64解码
                                    audio_data = base64.b64decode(attr_value)
                                    logging.info(f"从响应对象的 {attr_name} 字段获取音频数据（base64），大小: {len(audio_data)} 字节")
                                    break
                                elif isinstance(attr_value, bytes):
                                    audio_data = attr_value
                                    logging.info(f"从响应对象的 {attr_name} 字段获取音频数据（字节），大小: {len(audio_data)} 字节")
                                    break
                            except Exception as e:
                                logging.debug(f"尝试从 {attr_name} 获取音频数据失败: {e}")
            except Exception as e:
                logging.debug(f"尝试从响应对象获取音频数据失败: {e}")
        
        if not audio_data:
            error_msg = "无法从TTS响应中提取音频数据"
            logging.error(f"{error_msg}")
            logging.error(f"响应对象类型: {type(response)}")
            logging.error(f"响应对象: {response}")
            if hasattr(response, 'output'):
                logging.error(f"响应output类型: {type(response.output)}")
                logging.error(f"响应output: {response.output}")
            # 尝试打印响应的所有属性
            try:
                logging.error(f"响应对象属性: {dir(response)}")
            except:
                pass
            raise RuntimeError(error_msg)
        
        # 保存音频数据到文件
        logging.info(f"保存音频数据到文件: {output_filename}, 大小: {len(audio_data)} 字节")
        with open(output_filename, 'wb') as f:
            f.write(audio_data)
        
        # 验证文件大小
        try:
            size = os.path.getsize(output_filename)
            logging.info(f"生成的音频文件大小: {size} 字节")
        except Exception as e:
            logging.error(f"获取文件大小失败: {e}")
            size = 0
        
        if size <= 0:
            try:
                if os.path.exists(output_filename):
                    os.remove(output_filename)
            except:
                pass
            raise RuntimeError(f'TTS生成的音频为空（文件大小: {size} 字节）')
        
        logging.info(f"TTS转换成功: {output_filename} ({size} 字节)")
        return output_filename
        
    except Exception as e:
        logging.error(f"TTS转换失败: {e}", exc_info=True)
        # 清理空文件
        if output_filename and os.path.exists(output_filename):
            try:
                size = os.path.getsize(output_filename)
                if size <= 0:
                    os.remove(output_filename)
            except:
                pass
        raise


import os
import time
import re
import logging
from typing import Optional

from backend.core.audio_utils import pcm_to_wav
from backend.integrations.dashscope import text_to_speech
from backend.core.settings_manager import settings_manager
from backend.core.utils import chunk_text

# 配置日志
logger = logging.getLogger(__name__)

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

def text_file_to_speech(text_file_path, voice_name='Cherry', output_dir=os.path.join('output','audio')):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    ts = time.strftime("%Y%m%d_%H%M%S")
    output_filename = os.path.join(output_dir, f"{ts}_merged_broadcast.pcm")
    with open(text_file_path, 'r', encoding='utf-8') as f:
        text = f.read()
    return text_to_speech(text, voice_name, output_filename)

def text_to_final_audio(text, voice_name=None, output_dir=os.path.join('output','audio')):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    ts = time.strftime('%Y%m%d_%H%M%S')
    pcm_file = os.path.join(output_dir, f"{ts}_merged_broadcast.pcm")
    t = (text or '').strip()
    if not t:
        raise ValueError('文本为空')
    if voice_name is None:
        tts_config = settings_manager.get_tts_config()
        voice_name = tts_config.get('default_voice', 'Cherry')
    chunks = chunk_text(t, max_len=500)
    if len(chunks) > 1:
        parts = []
        for i, c in enumerate(chunks, 1):
            part_pcm = os.path.join(output_dir, f"{ts}_part_{i:03d}.pcm")
            text_to_speech(c, voice_name, part_pcm)
            parts.append(part_pcm)
        merge_audio_files(parts, pcm_file)
    else:
        text_to_speech(t, voice_name, pcm_file)
    wav_file = pcm_file.replace('.pcm', '.wav')
    try:
        pcm_to_wav(pcm_file, wav_file, sample_rate=24000, bit_depth=16, channels=1)
        return wav_file
    except Exception:
        return pcm_file

def process_broadcast_to_speech(broadcast_file_path, output_dir=os.path.join('output','audio')):
    """
    处理播客脚本，将其转换为语音
    会自动从配置中读取男生和女生的音色设置
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    try:
        # 获取音色配置
        tts_config = settings_manager.get_tts_config()
        male_voice = tts_config.get('male_voice', 'Ethan')
        female_voice = tts_config.get('female_voice', 'Cherry')
        tts_model = tts_config.get('model', 'qwen3-tts-flash')
        
        dialogue_segments = parse_broadcast_content(broadcast_file_path)
        if not dialogue_segments:
            logging.warning(f"未从播客脚本中解析到对话片段: {broadcast_file_path}")
            raise ValueError("播客脚本中未找到有效的对话内容")
        
        logging.info(f"解析到 {len(dialogue_segments)} 个对话片段")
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
                logging.info(f"正在生成第 {i+1}/{len(dialogue_segments)} 段音频: {speaker}")
                text_to_speech(text, voice_name, output_filename, model=tts_model)
                audio_files.append(output_filename)
                logging.info(f"第 {i+1} 段音频生成成功")
            except Exception as e:
                logging.error(f"生成第 {i+1} 段音频失败: {e}", exc_info=True)
                # 清理失败的文件
                if os.path.exists(output_filename):
                    try:
                        os.remove(output_filename)
                    except:
                        pass
                # 继续处理下一段，但记录错误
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

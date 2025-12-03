import os
import time
import re
import wave
from typing import Optional

from backend.core.audio_utils import pcm_to_wav
from backend.integrations.dashscope import text_to_speech
from backend.core.settings_manager import settings_manager
from backend.core.utils import chunk_text


def parse_broadcast_content(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        pattern = r'(Host|Learner|Expert|男生|女生|主持人|学习者|专家)\s*[:：]\s*(.+?)(?=(?:Host|Learner|Expert|男生|女生|主持人|学习者|专家)\s*[:：]|$)'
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
        merged_frames = bytearray()
        # 优先按WAV解析并提取帧，无法解析则按原始PCM字节追加
        for audio_file in audio_files:
            if not os.path.exists(audio_file):
                continue
            data_bytes = b""
            try:
                with wave.open(audio_file, 'rb') as wf:
                    nframes = wf.getnframes()
                    if nframes > 0:
                        data_bytes = wf.readframes(nframes)
            except Exception:
                with open(audio_file, 'rb') as infile:
                    data_bytes = infile.read()
            if data_bytes:
                merged_frames.extend(data_bytes)
        with open(output_filename, 'wb') as outfile:
            outfile.write(merged_frames)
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
        # Check if file is empty
        if os.path.getsize(broadcast_file_path) == 0:
            raise ValueError("播客脚本文件为空，无法生成音频。请检查脚本生成步骤。")

        tts_config = settings_manager.get_tts_config()
        tts_model = tts_config.get('model', 'qwen3-tts-flash')
        
        dialogue_segments = parse_broadcast_content(broadcast_file_path)
        if not dialogue_segments:
            raise ValueError("播客脚本中未找到有效的对话内容")
        
        audio_files = []
        for i, (speaker, text) in enumerate(dialogue_segments):
            if speaker in ('男生', 'Host', '主持人'):
                voice_name = 'Ryan'
            elif speaker in ('女生', 'Learner', '学习者'):
                voice_name = 'Cherry'
            elif speaker in ('Expert', '专家'):
                voice_name = 'Ethan'
            else:
                voice_name = 'Cherry'
            
            print(f"正在生成第 {i+1}/{len(dialogue_segments)} 段音频: {speaker}, 文本长度: {len(text)}")
            
            # 检查文本长度，如果超过600字符则分割处理
            if len(text) > 600:
                print(f"文本长度超过600字符，将分割为多个片段处理")
                chunks = chunk_text(text, max_len=500)  # 使用500字符确保不超过600限制
                segment_audio_files = []
                
                for j, chunk in enumerate(chunks):
                    chunk_filename = os.path.join(output_dir, f'{speaker}_{i+1:03d}_part_{j+1:03d}.pcm')
                    try:
                        print(f"  处理片段 {j+1}/{len(chunks)}, 长度: {len(chunk)}")
                        text_to_speech(chunk, voice_name, chunk_filename, model=tts_model)
                        segment_audio_files.append(chunk_filename)
                    except Exception as e:
                        print(f"  处理片段 {j+1} 失败: {e}")
                        if os.path.exists(chunk_filename):
                            try:
                                os.remove(chunk_filename)
                            except:
                                pass
                
                # 合并该说话人的所有片段
                if segment_audio_files:
                    merged_segment_file = os.path.join(output_dir, f'{speaker}_{i+1:03d}.pcm')
                    merge_audio_files(segment_audio_files, merged_segment_file)
                    audio_files.append(merged_segment_file)
                    print(f"第 {i+1} 段音频生成成功（由 {len(chunks)} 个片段合并）")
                    
                    # 清理临时片段文件
                    for chunk_file in segment_audio_files:
                        if os.path.exists(chunk_file):
                            try:
                                os.remove(chunk_file)
                            except:
                                pass
            else:
                # 文本长度在限制内，直接处理
                output_filename = os.path.join(output_dir, f'{speaker}_{i+1:03d}.pcm')
                try:
                    text_to_speech(text, voice_name, output_filename, model=tts_model)
                    audio_files.append(output_filename)
                    print(f"第 {i+1} 段音频生成成功")
                except Exception as e:
                    print(f"生成第 {i+1} 段音频失败: {e}")
                    if os.path.exists(output_filename):
                        try:
                            os.remove(output_filename)
                        except:
                            pass
                    # 继续处理下一段，但记录错误
                    continue
        if audio_files:
            final_pcm = os.path.join(output_dir, 'merged_broadcast.pcm')
            merge_audio_files(audio_files, final_pcm)

            final_wav = final_pcm.replace('.pcm', '.wav')
            try:
                pcm_to_wav(final_pcm, final_wav, sample_rate=24000, bit_depth=16, channels=1)
                result_path = final_wav
            except Exception:
                result_path = final_pcm

            # 音频合并完毕以后，删除所有以Expert、Host、Learner开头的音频片段文件
            try:
                for filename in os.listdir(output_dir):
                    if filename.startswith(('Expert_', 'Host_', 'Learner_')):
                        file_path = os.path.join(output_dir, filename)
                        os.remove(file_path)
            except Exception as e:
                print(f"清理临时音频片段时出错: {e}")

            return result_path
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

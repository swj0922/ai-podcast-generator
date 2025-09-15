import os
import wave
from pydub import AudioSegment

def pcm_to_mp3(pcm_file, mp3_file, sample_rate=24000, bit_depth=16, channels=1, bitrate='192k'):
    """
    将PCM文件转换为MP3文件
    
    参数:
    pcm_file: 输入PCM文件路径
    mp3_file: 输出MP3文件路径
    sample_rate: 采样率（Hz），如16000、44100
    bit_depth: 位深度，如16、32
    channels: 声道数，1=单声道，2=立体声
    bitrate: MP3比特率，如'128k', '192k', '320k'
    """
    try:
        # 首先将PCM转换为WAV（临时步骤）
        temp_wav_file = mp3_file.replace('.mp3', '_temp.wav')
        
        # 打开PCM文件（二进制只读模式）
        with open(pcm_file, 'rb') as pcm_f:
            pcm_data = pcm_f.read()
        
        # 创建WAV文件并写入头部信息
        with wave.open(temp_wav_file, 'wb') as wav_f:
            # 设置声道数
            wav_f.setnchannels(channels)
            # 设置样本宽度（字节数）= 位深度 / 8
            wav_f.setsampwidth(bit_depth // 8)
            # 设置采样率
            wav_f.setframerate(sample_rate)
            # 写入PCM数据
            wav_f.writeframes(pcm_data)
        
        # 使用pydub将WAV转换为MP3
        audio = AudioSegment.from_wav(temp_wav_file)
        audio.export(mp3_file, format='mp3', bitrate=bitrate)
        
        # 删除临时WAV文件
        if os.path.exists(temp_wav_file):
            os.remove(temp_wav_file)
        
        print(f"转换完成：{mp3_file}")
        
    except Exception as e:
        print(f"转换失败：{e}")
        # 如果出错，尝试删除临时文件
        temp_wav_file = mp3_file.replace('.mp3', '_temp.wav')
        if os.path.exists(temp_wav_file):
            os.remove(temp_wav_file)
        raise

def direct_pcm_to_mp3(pcm_file, mp3_file, sample_rate=24000, bit_depth=16, channels=1, bitrate='192k'):
    """
    直接将PCM文件转换为MP3文件（不创建临时WAV文件）
    
    参数:
    pcm_file: 输入PCM文件路径
    mp3_file: 输出MP3文件路径
    sample_rate: 采样率（Hz），如16000、44100
    bit_depth: 位深度，如16、32
    channels: 声道数，1=单声道，2=立体声
    bitrate: MP3比特率，如'128k', '192k', '320k'
    """
    try:
        # 读取PCM数据
        with open(pcm_file, 'rb') as pcm_f:
            pcm_data = pcm_f.read()
        
        # 根据位深度确定样本宽度
        sample_width = bit_depth // 8
        
        # 创建AudioSegment对象
        audio = AudioSegment(
            pcm_data,
            frame_rate=sample_rate,
            sample_width=sample_width,
            channels=channels
        )
        
        # 导出为MP3
        audio.export(mp3_file, format='mp3', bitrate=bitrate)
        
        print(f"转换完成：{mp3_file}")
        
    except Exception as e:
        print(f"转换失败：{e}")
        raise

def batch_pcm_to_mp3(pcm_files, output_dir=None, sample_rate=24000, bit_depth=16, channels=1, bitrate='192k'):
    """
    批量将PCM文件转换为MP3文件
    
    参数:
    pcm_files: PCM文件路径列表
    output_dir: 输出目录，如果为None，则与输入文件同目录
    sample_rate: 采样率（Hz）
    bit_depth: 位深度
    channels: 声道数
    bitrate: MP3比特率
    
    返回:
    成功转换的MP3文件路径列表
    """
    mp3_files = []
    
    for pcm_file in pcm_files:
        try:
            # 确定输出文件路径
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
                basename = os.path.basename(pcm_file)
                mp3_file = os.path.join(output_dir, basename.replace('.pcm', '.mp3'))
            else:
                mp3_file = pcm_file.replace('.pcm', '.mp3')
            
            # 转换文件
            direct_pcm_to_mp3(pcm_file, mp3_file, sample_rate, bit_depth, channels, bitrate)
            mp3_files.append(mp3_file)
            
        except Exception as e:
            print(f"转换文件 {pcm_file} 失败：{e}")
    
    return mp3_files

# 示例：转换单声道、24000Hz、16位的PCM文件
if __name__ == "__main__":
    # 转换单个文件
    pcm_to_mp3(
        pcm_file="audio_output/merged_broadcast.pcm",
        mp3_file="audio_output/merged_broadcast.mp3",
        sample_rate=24000,  # 根据实际PCM文件的采样率设置
        bit_depth=16,       # 根据实际PCM文件的位深度设置
        channels=1,         # 根据实际PCM文件的声道数设置
        bitrate='192k'      # MP3比特率
    )
    
    # 或者使用直接转换方法
    # direct_pcm_to_mp3(
    #     pcm_file="audio_output/merged_broadcast.pcm",
    #     mp3_file="audio_output/merged_broadcast.mp3",
    #     sample_rate=24000,
    #     bit_depth=16,
    #     channels=1,
    #     bitrate='192k'
    # )
    
    # 批量转换示例
    # pcm_files = ["audio_output/segment1.pcm", "audio_output/segment2.pcm"]
    # batch_pcm_to_mp3(pcm_files, output_dir="audio_output/mp3")
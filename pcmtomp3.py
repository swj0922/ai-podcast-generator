import wave

def pcm_to_mp3(pcm_file, mp3_file, sample_rate=24000, bit_depth=16, channels=1):
    """
    将PCM文件转换为MP3文件
    
    参数:
    pcm_file: 输入PCM文件路径
    mp3_file: 输出MP3文件路径
    sample_rate: 采样率（Hz），如16000、44100
    bit_depth: 位深度，如16、32
    channels: 声道数，1=单声道，2=立体声
    """
    # 打开PCM文件（二进制只读模式）
    with open(pcm_file, 'rb') as pcm_f:
        pcm_data = pcm_f.read()
    
    # 创建WAV文件并写入头部信息
    with wave.open(mp3_file, 'wb') as mp3_f:
        # 设置声道数
        mp3_f.setnchannels(channels)
        # 设置样本宽度（字节数）= 位深度 / 8
        mp3_f.setsampwidth(bit_depth // 8)
        # 设置采样率
        mp3_f.setframerate(sample_rate)
        # 写入PCM数据
        mp3_f.writeframes(pcm_data)
    
    print(f"转换完成：{mp3_file}")

# 示例：转换单声道、16000Hz、16位的PCM文件
if __name__ == "__main__":
    # 转换 merged_broadcast.pcm 为 MP3 文件
    pcm_to_mp3(
        pcm_file="audio_output/merged_broadcast.pcm",
        wav_file="audio_output/merged_broadcast.wav",
        sample_rate=24000,  # 根据实际PCM文件的采样率设置
        bit_depth=16,       # 根据实际PCM文件的位深度设置
        channels=1          # 根据实际PCM文件的声道数设置
    )

import os
import wave
from pydub import AudioSegment

def pcm_to_mp3(pcm_file, mp3_file, sample_rate=24000, bit_depth=16, channels=1, bitrate='192k'):
    try:
        temp_wav_file = mp3_file.replace('.mp3', '_temp.wav')
        with open(pcm_file, 'rb') as pcm_f:
            pcm_data = pcm_f.read()
        with wave.open(temp_wav_file, 'wb') as wav_f:
            wav_f.setnchannels(channels)
            wav_f.setsampwidth(bit_depth // 8)
            wav_f.setframerate(sample_rate)
            wav_f.writeframes(pcm_data)
        audio = AudioSegment.from_wav(temp_wav_file)
        audio.export(mp3_file, format='mp3', bitrate=bitrate)
        if os.path.exists(temp_wav_file):
            os.remove(temp_wav_file)
    except Exception as e:
        temp_wav_file = mp3_file.replace('.mp3', '_temp.wav')
        if os.path.exists(temp_wav_file):
            os.remove(temp_wav_file)
        raise

def direct_pcm_to_mp3(pcm_file, mp3_file, sample_rate=24000, bit_depth=16, channels=1, bitrate='192k'):
    try:
        with open(pcm_file, 'rb') as pcm_f:
            pcm_data = pcm_f.read()
        sample_width = bit_depth // 8
        audio = AudioSegment(
            pcm_data,
            frame_rate=sample_rate,
            sample_width=sample_width,
            channels=channels
        )
        audio.export(mp3_file, format='mp3', bitrate=bitrate)
    except Exception as e:
        raise

def batch_pcm_to_mp3(pcm_files, output_dir=None, sample_rate=24000, bit_depth=16, channels=1, bitrate='192k'):
    mp3_files = []
    for pcm_file in pcm_files:
        try:
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
                basename = os.path.basename(pcm_file)
                mp3_file = os.path.join(output_dir, basename.replace('.pcm', '.mp3'))
            else:
                mp3_file = pcm_file.replace('.pcm', '.mp3')
            direct_pcm_to_mp3(pcm_file, mp3_file, sample_rate, bit_depth, channels, bitrate)
            mp3_files.append(mp3_file)
        except Exception as e:
            pass
    return mp3_files
import os
import wave
from pydub import AudioSegment

def pcm_to_wav(pcm_file, wav_file, sample_rate=24000, bit_depth=16, channels=1):
    try:
        with open(pcm_file, 'rb') as pcm_f:
            pcm_data = pcm_f.read()
        with wave.open(wav_file, 'wb') as wav_f:
            wav_f.setnchannels(channels)
            wav_f.setsampwidth(bit_depth // 8)
            wav_f.setframerate(sample_rate)
            wav_f.writeframes(pcm_data)
    except Exception as e:
        raise

def batch_pcm_to_wav(pcm_files, output_dir=None, sample_rate=24000, bit_depth=16, channels=1):
    wav_files = []
    for pcm_file in pcm_files:
        try:
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
                basename = os.path.basename(pcm_file)
                wav_file = os.path.join(output_dir, basename.replace('.pcm', '.wav'))
            else:
                wav_file = pcm_file.replace('.pcm', '.wav')
            pcm_to_wav(pcm_file, wav_file, sample_rate, bit_depth, channels)
            wav_files.append(wav_file)
        except Exception as e:
            pass
    return wav_files
import requests
import time
import os

# 导入Prometheus监控模块
try:
    from backened.monitoring.prometheus import monitor_function_usage, metrics
    PROMETHEUS_AVAILABLE = True
except ImportError:
    print("警告：未找到prometheus_metrics模块，监控功能将不可用")
    PROMETHEUS_AVAILABLE = False

# 配置信息（需在Buzzsprout平台获取API密钥）
API_KEY = "9c0914471d0a2b48cd293548e39a33b0"
PODCAST_ID = "2537273"
BASE_URL = f"https://www.buzzsprout.com/api/{PODCAST_ID}"

# 上传音频文件的函数
@monitor_function_usage('upload_episode') if PROMETHEUS_AVAILABLE else lambda func: func
def upload_episode_to_buzzsprout(title, audio_file_path='podcast_output/audio_output/merged_broadcast.mp3'):
    url = f"{BASE_URL}/episodes.json"

    # 检查文件是否存在并获取文件大小
    if not os.path.exists(audio_file_path):
        print(f"错误：音频文件不存在: {audio_file_path}")
        return None
        
    file_size = os.path.getsize(audio_file_path)
    print(f"正在上传音频文件到Buzzsprout...")
    print(f"文件路径: {audio_file_path}")
    print(f"文件大小: {file_size} 字节")
    
    # 添加正确的请求头，包括Token认证
    headers = {
        # 模拟浏览器访问
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        # 指定期望接收JSON格式的响应
        "Accept": "application/json",
        "Authorization": f"Token token={API_KEY}"
    }
    
    # 读取音频文件
    with open(audio_file_path, "rb") as audio_file:
        # 尝试不同的文件上传格式
        files = {
            "audio_file": (os.path.basename(audio_file_path), audio_file, "audio/mpeg")
        }
        
        # 构建请求数据
        data = {
            "title": title,
            # 可添加其他参数：描述、发布时间、标签等
        }
        
        # 发送请求
        print("发送API请求...")
        print(f"请求URL: {url}")
        print(f"使用Token认证: Token token={API_KEY[:10]}...")
        print(f"文件参数: audio_file={os.path.basename(audio_file_path)}")
        
        response = requests.post(
            url,
            data=data,
            files=files,
            headers=headers
        )
    
    print(f"响应状态码: {response.status_code}")
    print(f"响应内容: {response.text}")
    
    # 记录上传结果指标
    if PROMETHEUS_AVAILABLE:
        if response.status_code == 201:
            metrics.record_upload_result(True, file_size)
        else:
            metrics.record_upload_result(False, file_size)
    
    if response.status_code == 201:
        print("音频上传成功，将自动同步到Spotify等平台")
        return response.json()
    else:
        print(f"上传失败：{response.text}")
        
        # 如果是认证问题，提供额外信息
        if response.status_code == 401:
            print("错误：API认证失败")
            print("请检查以下事项：")
            print("1. API密钥是否正确")
            print("2. 播客ID是否正确")
            print("3. API密钥是否有上传权限")
        
        # 如果是请求格式问题，提供额外信息
        if response.status_code == 400 or response.status_code == 422:
            print("错误：请求格式不正确")
            print("请检查以下事项：")
            print("1. 请求参数名称是否正确")
            print("2. 文件格式是否正确")
            print("3. 必填参数是否完整")
        
        return None

# 使用示例
if __name__ == "__main__":
    # 添加延迟，避免请求过于频繁
    time.sleep(2)
    
    upload_episode_to_buzzsprout(
        title="我的新节目-带音频文件",
        audio_file_path=r"D:\桌面\学习资料\项目\播客制作\podcast_output_20250914_131415\audio_output\merged_broadcast.mp3",
    )
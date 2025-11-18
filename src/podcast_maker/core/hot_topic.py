"""
获取今日头条热门话题的Python代码。
"""
import contextlib
import json
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# 导入Prometheus监控模块
try:
    from podcast_maker.monitoring.prometheus import monitor_function_usage, metrics
    PROMETHEUS_AVAILABLE = True
except ImportError:
    print("警告：未找到prometheus_metrics模块，监控功能将不可用")
    PROMETHEUS_AVAILABLE = False


# 设置了HTTP请求的重试策略：最多重试3次，重试间隔0.5秒，对于400-600状态码的请求会进行重试
RETRIES = Retry(total=3,
                backoff_factor=0.5,
                status_forcelist=[k for k in range(400, 600)])

# 获取热门话题的API地址
HOT_URL = "https://i-lq.snssdk.com/api/feed/hotboard_online/v1/"

# 创建了一个上下文管理器，用于管理HTTP会话，自动处理会话的创建和关闭，并应用重试策略
@contextlib.contextmanager
def request_session():
    s = requests.session()
    try:
        # s.mount()告诉Session对象：当请求匹配特定前缀的URL时，使用指定的适配器来处理请求
        # HTTPAdapter是requests库中的一个适配器类，它负责处理HTTP/HTTPS请求
        s.mount("http://", HTTPAdapter(max_retries=RETRIES))
        s.mount("https://", HTTPAdapter(max_retries=RETRIES))
        yield s
    finally:
        s.close()


# 向今日头条API发送请求获取热门话题
@monitor_function_usage('hot_topic_search') if PROMETHEUS_AVAILABLE else lambda func: func
def get_hot_topic(num=10):
    items = []
    resp = None
    try:
        with request_session() as s:
            # 请求参数包括类别('hotboard_online')和数量('50')
            params = {'category': 'hotboard_online',
                        'count': f'{num}'}
            resp = s.get(HOT_URL, params=params)
            # 解析返回的JSON数据，提取热门话题列表
            obj = resp.json()
            items = obj['data']
    except:
        print('get hot search failed')
    
    result = ""
    for i in items:
        content = json.loads(i['content'])
        title = content['raw_data']['title']
        result += title + "\n"
    return result


if __name__ == "__main__":
    result = get_hot_topic(10)
    print(result)


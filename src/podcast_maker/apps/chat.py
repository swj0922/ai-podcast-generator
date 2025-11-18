from dotenv import load_dotenv
from dotenv import load_dotenv
import os
from datetime import datetime
import time
import threading

# 允许模型调用的函数
from podcast_maker.core.hot_topic import get_hot_topic
from podcast_maker.apps.pipeline import PodcastPipeline
from podcast_maker.integrations.upload import upload_episode_to_buzzsprout

# 使用mysql记录模型生成信息
from podcast_maker.db.model_usage_tracker import ModelUsageTracker

# 导入模型管理器
from podcast_maker.db.model_manager import model_manager

# 导入Prometheus指标监控
from podcast_maker.monitoring.prometheus import metrics, monitor_model_call, monitor_function_usage

# 定义获取热点的函数信息
get_hot_topic_declaration = {
    "name": "get_hot_topic",
    "description": "获取热搜版的热点话题",
    "parameters": {
        "type": "object",
        "properties": {
            "num": {
                "type": "integer",
                "description": "需要获取多少个热点话题",
            },
        },
        "required": ["num"],
    },
}

# 定义生成播客的函数信息
gen_broadcast_declaration = {
    "name": "gen_broadcast",
    "description": "根据指定话题生成播客",
    "parameters": {
        "type": "object",
        "properties": {
            "specific_topic": {
                "type": "string",
                "description": "要生成播客的话题",
            },
            "language": {
                "type": "string",
                "enum": ["english", "chinese"],
                "description": "播客具体内容所使用的语言，可供选择的语言有：english和chinese",
            }
        },
        "required": ["specific_topic", "language"],
    },
}

upload_voice_declaration = {
    "name": "upload_voice",
    "description": "将生成好的播客上传到播客平台",
    "parameters": {
        "type": "object",
        "properties": {
            "title": {
                "type": "string",
                "description": "播客的标题",
            }
        },
        "required": ["title"],
    },
}

# 从.env文件加载环境变量
load_dotenv()

# 获取模型名称
MODEL_NAME = os.getenv("MODEL_NAME", "gemini-2.5-flash")  # 若没有设置模型，则默认使用gemini-2.5-flash

# 获取模型实例
model = model_manager.get_model(MODEL_NAME)

# 新增：统一的播客生成工具声明（内部先分类再路由）
generate_podcast_declaration = {
    "name": "generate_podcast",
    "description": "根据用户意图生成播客：news|jokes|bedtime|science，内部先分类再路由",
    "parameters": {
        "type": "object",
        "properties": {
            "type": {
                "type": "string",
                "enum": ["news", "jokes", "bedtime", "science"],
                "description": "期望类型，工具会先用模型判别最终类型"
            },
            "topic": {"type": "string", "description": "主题或关键词"},
            "language": {"type": "string", "enum": ["english", "chinese"], "description": "语言"},
            "audience_age": {"type": "integer", "description": "适龄（仅睡前故事可用）"}
        },
        "required": ["language"]
    }
}

# 定义工具列表
tools = [get_hot_topic_declaration, gen_broadcast_declaration, upload_voice_declaration, generate_podcast_declaration]

# 定义对话历史类，用于维护记忆功能
class ChatMemory:
    def __init__(self):
        self.conversation_history = []
    
    def add_message(self, role, text):
        """添加消息到对话历史"""
        self.conversation_history.append({
            "role": role,
            "text": text
        })
    
    def get_conversation_history(self):
        """获取完整的对话历史"""
        return self.conversation_history
    
    def clear_history(self):
        """清空对话历史"""
        self.conversation_history = []
    
    def get_last_exchange(self):
        """获取最后一次对话交换（用户消息和模型回复）"""
        if len(self.conversation_history) >= 2:
            return self.conversation_history[-2:]
        return self.conversation_history

# 创建对话记忆实例
chat_memory = ChatMemory()

# 创建模型使用情况跟踪器
usage_tracker = ModelUsageTracker()

def process_user_input(user_input):
    """处理用户输入并生成回复"""
    # 添加用户消息到对话历史
    chat_memory.add_message("user", user_input)
    
    # 获取完整的对话历史
    contents = chat_memory.get_conversation_history()
    
    # 记录开始时间
    start_time = datetime.now()
    
    # 发送请求到模型
    response = model.generate_content_with_tools(contents, tools)
    print(response)
    # 记录结束时间
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    # 处理模型响应
    response_text = response.get("text")
    function_call = response.get("function_call")
    model_version = MODEL_NAME
    usage_metadata = response.get("usage_metadata")

    # 记录模型使用情况到Prometheus
    if usage_metadata:
        prompt_tokens = usage_metadata.get("prompt_tokens", 0)
        completion_tokens = usage_metadata.get("completion_tokens", 0)
        
        # 记录模型请求指标
        metrics.record_model_request(
            model_name=model_version,
            function_name="process_user_input",
            duration=duration,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens
        )
    
    # 记录模型使用情况
    if usage_metadata:
        function_call_dict = None
        func_name = None
        if function_call:
            # 所有模型现在都返回OpenAI格式的字典类型
            func_name = function_call.get("name", None)
            func_args = function_call.get("arguments", {})
            # 如果arguments是字符串，需要解析为字典
            if isinstance(func_args, str):
                try:
                    import json
                    func_args = json.loads(func_args)
                except:
                    func_args = {}
            function_call_dict = {
                "name": func_name,
                "args": func_args
            }
        
        usage_tracker.log_model_usage(
            model_name=model_version,
            start_time=start_time,
            end_time=end_time,
            usage_metadata={
                'prompt_tokens': usage_metadata.get("prompt_tokens", 0),
                'completion_tokens': usage_metadata.get("completion_tokens", 0),
                'total_tokens': usage_metadata.get("total_tokens", 0)
            },
            user_input=user_input,
            model_response=response_text,
            function_call=func_name 
        )
    
    # 如果有函数调用，执行函数
    if function_call:
        print(f"Function call: {function_call}")
        
        func_name = function_call.get("name")
        func_args = function_call.get("arguments", {})
        # 如果arguments是字符串，需要解析为字典
        if isinstance(func_args, str):
            try:
                import json
                func_args = json.loads(func_args)
            except:
                func_args = {}
        
        if func_name == "get_hot_topic":
            # 记录功能使用情况
            metrics.record_function_usage("get_hot_topic")
            
            # 记录函数执行开始时间
            func_start_time = time.time()
            
            result = get_hot_topic(**func_args)
            
            # 记录函数执行时间
            func_duration = time.time() - func_start_time
            metrics.record_pipeline_step_duration("get_hot_topic", func_duration)
            
            print(f"Function execution result: {result}")
            # 将函数执行结果添加到对话历史
            chat_memory.add_message("assistant", f"获取到热点话题：{result}")
            return f"获取到热点话题：{result}"
            
        elif func_name == "gen_broadcast":
            # 记录功能使用情况
            metrics.record_function_usage("gen_broadcast")
            
            specific_topic = func_args.get("specific_topic")
            language = func_args.get("language")
            
            # 记录函数执行开始时间
            func_start_time = time.time()
            
            pipeline = PodcastPipeline()
            result = pipeline.broadcast_pipeline(
                specific_topic=specific_topic, 
                language=language
            )
            
            # 记录函数执行时间
            func_duration = time.time() - func_start_time
            metrics.record_pipeline_duration(language, func_duration)
            
            print(f"Function execution result: {result}")
            # 将函数执行结果添加到对话历史
            chat_memory.add_message("assistant", f"已生成播客：{result}")
            return f"已生成播客：{result}"

        elif func_name == "upload_voice":
            # 记录功能使用情况
            metrics.record_function_usage("upload_voice")
            
            # 记录函数执行开始时间
            func_start_time = time.time()
            
            result = upload_episode_to_buzzsprout(**func_args)
            
            # 记录函数执行时间
            func_duration = time.time() - func_start_time
            metrics.record_pipeline_step_duration("upload_voice", func_duration)
            
            print(f"Function execution result: {result}")
            # 将函数执行结果添加到对话历史
            chat_memory.add_message("assistant", f"已上传播客：{result}")
            return f"已上传播客：{result}"

        elif func_name == "generate_podcast":
            metrics.record_function_usage("generate_podcast")
            func_start_time = time.time()

            topic = func_args.get("topic")
            language = func_args.get("language", "chinese")
            audience_age = func_args.get("audience_age")

            try:
                classify_prompt = (
                    f"请根据用户需求在如下类型中选择一个并仅输出该单词: news|jokes|bedtime|science。\n"
                    f"用户输入: {chat_memory.get_last_exchange()[-1]['text']}\n"
                    f"仅输出: news 或 jokes 或 bedtime 或 science"
                )
                type_result = model.generate_content(classify_prompt, temperature=0)
                chosen_type = type_result.strip().lower()
                if chosen_type not in {"news","jokes","bedtime","science"}:
                    chosen_type = "news"

                if chosen_type == "news":
                    pipeline = PodcastPipeline()
                    result = pipeline.broadcast_pipeline(
                        specific_topic=topic,
                        language=language
                    )
                    func_duration = time.time() - func_start_time
                    metrics.record_pipeline_duration(language, func_duration)
                    chat_memory.add_message("assistant", f"已生成新闻播客：{result}")
                    return f"已生成新闻播客：{result}"

                else:
                    from podcast_maker.agents.jokes_agent import JokesAgent
                    from podcast_maker.agents.bedtime_agent import BedtimeAgent
                    from podcast_maker.agents.science_agent import ScienceAgent
                    from podcast_maker.tts.voice import text_file_to_speech
                    from podcast_maker.audio.pcmtomp3 import pcm_to_mp3
                    import os

                    if chosen_type == "jokes":
                        agent = JokesAgent(MODEL_NAME)
                        script_path = agent.run(topic, language)
                        voice_name = "Cherry"
                    elif chosen_type == "bedtime":
                        agent = BedtimeAgent(MODEL_NAME)
                        script_path = agent.run(topic, language, audience_age)
                        voice_name = "Cherry"
                    else:
                        agent = ScienceAgent(MODEL_NAME)
                        script_path = agent.run(topic, language)
                        voice_name = "Ethan"

                    pcm_path = text_file_to_speech(script_path, voice_name=voice_name)
                    mp3_path = pcm_path.replace(".pcm", ".mp3")
                    try:
                        pcm_to_mp3(pcm_path, mp3_path, sample_rate=24000, bit_depth=16, channels=1, bitrate='192k')
                        final_audio = mp3_path
                    except Exception:
                        final_audio = pcm_path

                    func_duration = time.time() - func_start_time
                    metrics.record_pipeline_duration(language, func_duration)

                    result = {
                        "type": chosen_type,
                        "script": script_path,
                        "audio": final_audio
                    }
                    chat_memory.add_message("assistant", f"已生成播客：{result}")
                    return f"已生成播客：{result}"

            except Exception as e:
                chat_memory.add_message("assistant", f"生成失败: {e}")
                return f"生成失败: {e}"
            
    # 如果没有函数调用，添加模型回复到对话历史
    if response_text:
        chat_memory.add_message("assistant", response_text)
        return response_text
    
    return "抱歉，我没有理解您的请求。"

def start_metrics_server():
    """在后台线程中启动Prometheus指标服务器"""
    try:
        print("[Metrics] 正在启动Prometheus指标服务器...")
        metrics.start_server(port=8000)
        print("[Metrics] ✅ Prometheus指标服务器已启动在端口8000")
        print("[Metrics] 📊 指标端点: http://localhost:8000/metrics")
    except Exception as e:
        print(f"[Metrics] ⚠️ 启动指标服务器失败: {e}")
        print("[Metrics] 可能端口8000已被占用，指标不会暴露但仍会记录")

def start_interactive_chat():
    """启动交互式聊天"""
    # 在后台线程中启动指标服务器
    metrics_thread = threading.Thread(target=start_metrics_server, daemon=True)
    metrics_thread.start()
    
    print("="*60)
    print("🎧 播客制作助手已启动！")
    print("="*60)
    print("📊 监控服务: http://localhost:8000/metrics")
    print("🔍 Prometheus: http://localhost:9090")
    print("📈 Grafana: http://localhost:3000")
    print("-"*60)
    print("输入'退出'结束对话。")
    print("输入'清空记忆'可以清空对话历史。")
    
    while True:
        user_input = input("\n您: ")
        
        if user_input.lower() in ['退出', 'exit', 'quit']:
            print("感谢使用，再见！")
            break
            
        if user_input.lower() in ['清空记忆', 'clear memory']:
            chat_memory.clear_history()
            print("对话历史已清空。")
            continue
        
        response = process_user_input(user_input)
        print(f"\n助手: {response}")


# 如果直接运行此脚本，启动交互式聊天
if __name__ == "__main__":
    try:
        start_interactive_chat()
    finally:
        # 确保在程序退出时关闭数据库连接
        usage_tracker.close()

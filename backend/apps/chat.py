from dotenv import load_dotenv
import os
from datetime import datetime
import time
import threading

# 允许模型调用的函数
from backend.core.hot_topic import get_hot_topic
from backend.apps.pipeline import PodcastPipeline
from backend.integrations.upload import upload_episode_to_buzzsprout

# 使用mysql记录模型生成信息
from backend.db.model_usage_tracker import ModelUsageTracker

# 导入模型管理器
from backend.db.model_manager import model_manager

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
generate_podcast_declaration = {
    "name": "generate_podcast",
    "description": "用于生成播客文本",
    "parameters": {
        "type": "object",
        "properties": {
            "topic": {"type": "string", "description": "播客主题"},
            "language": {"type": "string", "enum": ["english", "chinese"], "description": "播客语言", "default":"chinese"}
        },
        "required": ["language"]
    }
}

synthesize_audio_declaration = {
    "name": "synthesize_audio",
    "description": "将播客脚本合成为音频",
    "parameters": {
        "type": "object",
        "properties": {
            "script_text": {"type": "string", "description": "要合成为音频的播客脚本内容"}
        },
        "required": ["script_text"]
    }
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

# 定义工具列表
tools = [get_hot_topic_declaration, upload_voice_declaration, generate_podcast_declaration, synthesize_audio_declaration]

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
            # 记录函数执行开始时间
            func_start_time = time.time()
            
            result = get_hot_topic(**func_args)
            
            print(f"Function execution result: {result}")
            # 将函数执行结果添加到对话历史
            chat_memory.add_message("assistant", f"获取到热点话题：{result}")
            return f"获取到热点话题：{result}"

        elif func_name == "upload_voice":
            # 记录函数执行开始时间
            func_start_time = time.time()
            
            result = upload_episode_to_buzzsprout(**func_args)
            
            print(f"Function execution result: {result}")
            # 将函数执行结果添加到对话历史
            chat_memory.add_message("assistant", f"已上传播客：{result}")
            return f"已上传播客：{result}"

        elif func_name == "generate_podcast":
            func_start_time = time.time()

            topic = func_args.get("topic")
            language = func_args.get("language", "chinese")
            chosen_type = func_args.get("type") or "science"

            try:
                if chosen_type == "news":
                    pipeline = PodcastPipeline()
                    result = pipeline.broadcast_pipeline(
                        specific_topic=topic,
                        language=language,
                        include_audio=False
                    )
                    try:
                        script_file = result.get("broadcast_file")
                        if script_file and os.path.exists(script_file):
                            with open(script_file, "r", encoding="utf-8") as f:
                                chat_memory.add_message("assistant", f.read())
                    except Exception:
                        pass
                    return result

                else:
                    from backend.agents.base import get_agent_and_voice

                    agent, voice_name, _ = get_agent_and_voice(chosen_type, MODEL_NAME)
                    script_path = agent.run(topic, language)
                    result = {"type": chosen_type, "script": script_path}
                    try:
                        if os.path.exists(script_path):
                            with open(script_path, "r", encoding="utf-8") as f:
                                chat_memory.add_message("assistant", f.read())
                    except Exception:
                        pass
                    return result

            except Exception as e:
                chat_memory.add_message("assistant", f"生成失败: {e}")
                return f"生成失败: {e}"

        elif func_name == "synthesize_audio":
            func_start_time = time.time()
            try:
                from backend.tts.voice import text_to_speech
                from backend.audio.pcmtomp3 import pcm_to_wav
                from backend.core.settings_manager import settings_manager
                podcast_type = func_args.get("type")
                voice_name_arg = func_args.get("voice_name")
                provided_text = func_args.get("script_text") or func_args.get("text")
                tts_cfg = settings_manager.get_tts_config()
                if voice_name_arg:
                    voice_name = voice_name_arg
                else:
                    if podcast_type == "science":
                        voice_name = tts_cfg.get("male_voice", "Ethan")
                    else:
                        voice_name = tts_cfg.get("default_voice", "Cherry")
                history = chat_memory.get_conversation_history()
                script_text = provided_text
                if not script_text:
                    for msg in reversed(history):
                        if msg.get("role") == "assistant" and msg.get("text") and len(msg.get("text")) > 100:
                            script_text = msg.get("text")
                            break
                if not script_text:
                    raise ValueError("未找到可合成的播客文本")
                out_dir = os.path.join("data", "output", "audio")
                os.makedirs(out_dir, exist_ok=True)
                ts = time.strftime("%Y%m%d_%H%M%S")
                pcm_file = os.path.join(out_dir, f"{ts}_merged_broadcast.pcm")
                text_to_speech(script_text, voice_name, pcm_file)
                wav_file = pcm_file.replace(".pcm", ".wav")
                try:
                    pcm_to_wav(pcm_file, wav_file, sample_rate=24000, bit_depth=16, channels=1)
                    final_audio = wav_file
                except Exception:
                    final_audio = pcm_file
                result = {"audio": final_audio}
                chat_memory.add_message("assistant", f"已合成音频：{result}")
                return result
            except Exception as e:
                chat_memory.add_message("assistant", f"合成失败: {e}")
                return f"合成失败: {e}"
            
    # 如果没有函数调用，添加模型回复到对话历史
    if response_text:
        chat_memory.add_message("assistant", response_text)
        return response_text
    
    return "抱歉，我没有理解您的请求。"

def start_interactive_chat():
    """启动交互式聊天"""
    print("="*60)
    print("🎧 播客制作助手已启动！")
    print("="*60)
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

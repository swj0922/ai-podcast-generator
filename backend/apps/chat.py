from dotenv import load_dotenv
import os

# 工具定义和对话记忆管理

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
    "description": "用于生成播客文本，涉及的播客类型有：新闻，笑话，睡前格式，科普",
    "parameters": {
        "type": "object",
        "properties": {
            "topic": {"type": "string", "description": "文本主题"},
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



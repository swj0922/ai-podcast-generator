from google import genai
from google.genai import types
from dotenv import load_dotenv
import os

# 允许模型调用的函数
from hot_topic import get_hot_topic
from pipeline import PodcastPipeline

# 定义获取热点的函数信息
get_hot_topic_declaration = {
    "name": "get_hot_topic",
    "description": "获取热点搜索的话题",
    "parameters": {
        "type": "object",
        "properties": {
            "num": {
                "type": "integer",
                "description": "Number of hot topics to get",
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
        },
        "required": ["specific_topic"],
    },
}

# 从.env文件加载环境变量
load_dotenv()

# 获取Gemini API密钥
gemini_api_key = os.getenv("GEMINI_API_KEY")

client = genai.Client()
tools = types.Tool(function_declarations=[get_hot_topic_declaration, gen_broadcast_declaration])
config = types.GenerateContentConfig(tools=[tools])

# 定义对话历史类，用于维护记忆功能
class ChatMemory:
    def __init__(self):
        self.conversation_history = []
    
    def add_message(self, role, text):
        """添加消息到对话历史"""
        self.conversation_history.append(
            types.Content(role=role, parts=[types.Part(text=text)])
        )
    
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

def process_user_input(user_input):
    """处理用户输入并生成回复"""
    # 添加用户消息到对话历史
    chat_memory.add_message("user", user_input)
    
    # 获取完整的对话历史
    contents = chat_memory.get_conversation_history()
    
    # 发送请求到模型
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=contents,
        config=config,
    )
    
    # 处理模型响应
    response_text = ""
    function_call = None
    
    for part in response.candidates[0].content.parts:
        if hasattr(part, 'text') and part.text:
            response_text += part.text
        if hasattr(part, 'function_call') and part.function_call:
            function_call = part.function_call
    
    # 如果有函数调用，执行函数
    if function_call:
        print(f"Function call: {function_call}")
        
        if function_call.name == "get_hot_topic":
            result = get_hot_topic(**function_call.args)
            print(f"Function execution result: {result}")
            # 将函数执行结果添加到对话历史
            chat_memory.add_message("model", f"获取到热点话题：{result}")
            return f"获取到热点话题：{result}"
            
        elif function_call.name == "gen_broadcast":
            pipeline = PodcastPipeline()
            result = pipeline.broadcast_pipeline(**function_call.args)
            print(f"Function execution result: {result}")
            # 将函数执行结果添加到对话历史
            chat_memory.add_message("model", f"已生成播客：{result}")
            return f"已生成播客：{result}"
    
    # 如果没有函数调用，添加模型回复到对话历史
    if response_text:
        chat_memory.add_message("model", response_text)
        return response_text
    
    return "抱歉，我没有理解您的请求。"

def start_interactive_chat():
    """启动交互式聊天"""
    print("欢迎使用！输入'退出'结束对话。")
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
    start_interactive_chat()

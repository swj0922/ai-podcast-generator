import os
import sys
from backend.models.model_manager import model_manager

from backend.agents.news.prompts import BROADCAST_PROMPT_CN, BROADCAST_PROMPT_EN

class BroadcastGenerator:
    def __init__(self, language="chinese", model_name="gemini-2.5-flash"):
        """初始化播客生成器"""
        # 保存语言参数
        self.language = language.lower()
        
        # 使用模型管理器获取模型
        self.model = model_manager.get_model(model_name)
        print(f"播客生成器已初始化，使用模型：{model_name}")
    
    def read_article_file(self, file_path: str) -> str:
        """读取生成的新闻文章文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            return content
        except FileNotFoundError:
            print(f"错误：文件 {file_path} 不存在")
            return ""
        except Exception as e:
            print(f"读取文件失败: {e}")
            return ""
    
    async def stream_generate_broadcast(self, news_content: str):
        """使用大模型流式生成播客对话"""
        # 根据语言参数选择不同的prompt
        if self.language == "english":
            prompt = BROADCAST_PROMPT_EN.format(news_content=news_content)
        else:  # 默认使用中文prompt
            prompt = BROADCAST_PROMPT_CN.format(news_content=news_content)
        
        try:
            async for token in self.model.stream_generate_content(prompt):
                if token:
                    yield token
        except Exception as e:
            print(f"播客生成失败: {e}")
            yield f"播客生成失败: {str(e)}"
    
    def save_broadcast(self, broadcast_text: str, output_file: str = None) -> str:
        """保存生成的播客文本到文件"""
        if output_file is None:
            output_file = f"broadcast_text.txt"
        
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(broadcast_text)
            return output_file
        except Exception as e:
            print(f"保存播客文本失败: {e}")
            return ""
    



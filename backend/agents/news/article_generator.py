import os
import sys
from backend.models.model_manager import model_manager

class ArticleGenerator:
    def __init__(self, model_name="gemini-2.5-flash"):
        """初始化文章生成器"""
        # 使用模型管理器获取模型
        self.model = model_manager.get_model(model_name)
        print(f"文章生成器已初始化，使用模型：{model_name}")
    
    def read_news_file(self, file_path: str) -> str:
        """读取新闻搜索结果文件"""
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
    
    
    async def stream_generate_article(self, content: str):
        """使用模型流式生成文章"""
        article_prompt = f"""
基于以下新闻搜索结果，请撰写一篇完整的新闻文章。

新闻搜索结果：
{content}

请按照以下要求撰写文章：
1. 文章结构清晰，逻辑通顺
2. 语言客观、准确，不要添加自己的猜测
3. 整合多个信息源的内容，形成完整的新闻叙述
4. 避免重复信息

请直接输出完整的新闻文章：
"""
        
        try:
            async for token in self.model.stream_generate_content(article_prompt):
                if token:
                    yield token
        except Exception as e:
            print(f"文章生成失败: {e}")
            yield f"文章生成失败: {str(e)}"
    
    def save_article(self, article: str, output_file: str = None) -> str:
        """保存生成的文章到文件"""
        if output_file is None:
            output_file = f"generated_article.txt"
        
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(article)
            return output_file
        except Exception as e:
            print(f"保存文章失败: {e}")
            return ""
    
    async def process_news_file(self, input_file: str, output_file: str = None) -> str:
        """处理新闻文件并生成文章"""
        print(f"正在读取文件: {input_file}")
        
        # 读取文件内容
        content = self.read_news_file(input_file)
        if not content:
            return ""
        
        print("正在生成文章...")
        
        # 生成文章
        # 使用流式生成，然后收集结果
        article = ""
        async for token in self.stream_generate_article(content):
            article += token
        
        if not article or "生成失败" in article:
            print("文章生成失败")
            return ""
        
        print("正在保存文章...")
        
        # 保存文章
        output_path = self.save_article(article, output_file)
        
        return output_path




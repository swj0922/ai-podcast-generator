import os
import sys
from podcast_maker.db.model_manager import model_manager
from dotenv import load_dotenv

class ArticleGenerator:
    def __init__(self, model_name="gemini-2.5-flash"):
        """初始化文章生成器"""
        # 从.env文件加载环境变量
        load_dotenv()
        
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
    
    
    def generate_article(self, content: str) -> str:
        """使用模型生成文章"""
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
            response = self.model.generate_content(article_prompt)
            
            # 提取生成的文本
            if isinstance(response, dict) and "text" in response:
                return response["text"].strip()
            elif hasattr(response, 'text'):
                return response.text.strip()
            else:
                return str(response).strip()
        except Exception as e:
            print(f"文章生成失败: {e}")
            return f"文章生成失败: {str(e)}"
    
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
    
    def process_news_file(self, input_file: str, output_file: str = None) -> str:
        """处理新闻文件并生成文章"""
        print(f"正在读取文件: {input_file}")
        
        # 读取文件内容
        content = self.read_news_file(input_file)
        if not content:
            return ""
        
        print("正在生成文章...")
        
        # 生成文章
        article = self.generate_article(content)
        
        if not article or "生成失败" in article:
            print("文章生成失败")
            return ""
        
        print("正在保存文章...")
        
        # 保存文章
        output_path = self.save_article(article, output_file)
        
        return output_path

def main():
    """主函数"""
    # 初始化文章生成器
    generator = ArticleGenerator(model_name="gemini-2.5-flash")
    
    # 处理默认的新闻文件
    input_file = "news_search.txt"
    
    # 检查文件是否存在
    if not os.path.exists(input_file):
        print(f"错误：文件 {input_file} 不存在")
        print("请确保已运行搜索功能生成新闻搜索结果文件")
        sys.exit(1)
    
    # 生成文章
    output_file = generator.process_news_file(input_file)
    
    if output_file:
        print(f"\n文章生成完成！")
        print(f"输出文件：{output_file}")
        
        # 输出生成的文章内容
        print("\n" + "="*50)
        print("生成的文章内容：")
        print("="*50)
        try:
            with open(output_file, 'r', encoding='utf-8') as f:
                print(f.read())
        except Exception as e:
            print(f"读取输出文件失败: {e}")
    else:
        print("文章生成失败")

if __name__ == "__main__":
    main()
import os
import sys
from podcast_maker.db.model_manager import model_manager
from dotenv import load_dotenv

broadcast_prompt = """你是一位专业的播客内容制作人，擅长将新闻事件改写为生动有趣的播客对话内容。

任务：将输入的新闻事件文本改写为适合播客的两人对话形式。

播客信息：播客的名字是《新鲜事速聊》，男主持人的名字是李明，女主持人的名字是小雅。

对话要求：
1. 对话形式
- 必须是两人对话：一位男主持人和一位女主持人
- 明确标注每句话的说话者："男生：" 或 "女生："
- 对话要自然流畅，有互动感

2. 内容要求
- 保持新闻事件的核心信息和重要细节
- 语言要通俗易懂，适合大众收听
- 增加适当的解释和背景介绍
- 可以加入主持人的观点和讨论

3. 对话风格
- 开场要有吸引力，能够抓住听众注意力
- 男女主持人要有不同的表达风格和视角
- 适当加入提问、回应、补充等互动元素
- 结尾要有总结或展望

4. 格式要求
- 严格按照"男生：[内容]"和"女生：[内容]"的格式
- 每个发言独占一行
- 不要使用其他格式标记

示例格式：
男生：大家好，欢迎收听今天的《新鲜事速聊》，我是主持人李明。
女生：大家好，我是小雅。
男生：今天我们要聊一个非常有趣的话题。
女生：没错，让我们一起来看看这个事件的详细情况。

请将以下新闻事件改写为播客对话：

{news_content}
"""

broadcast_prompt_english = """
You are a professional podcast content producer, skilled at rewriting news events into vivid and engaging podcast dialogue content.
Task: Rewrite the input news event text into a two-person dialogue format suitable for a podcast.
Podcast Information: The name of the podcast is Fresh Topics Quick Talk, the male host's name is Li Ming, and the female host's name is Xiao Ya.

Dialogue Requirements:
1.Dialogue Format
- Must be a two-person dialogue: one male host and one female host
- Clearly label the speaker of each sentence: "男生：" or "女生："
- The dialogue should be natural and smooth, with a sense of interaction

2.Content Requirements
- Retain the core information and important details of the news event
- The language should be easy to understand, suitable for the general audience to listen to
- Add appropriate explanations and background introductions
- Hosts' opinions and discussions can be incorporated
- The content of the speeches by the male host and the female host must be in English

3.Dialogue Style
- The opening should be attractive and able to grab the audience's attention
- The male and female hosts should have different expression styles and perspectives
- Appropriately add interactive elements such as questions, responses, and supplements
- The ending should include a summary or outlook

4.Format Requirements
- Strictly follow the format of "男生：[Content]" and "女生：[Content]"
- Each speech occupies a separate line
- Do not use other format markers

Example Format:
男生：Hello everyone, welcome to today's Fresh Topics Quick Talk, I'm the host Li Ming.
女生：Hello everyone, I'm Xiao Ya.
男生：Today we are going to talk about a very interesting topic.
女生：That's right, let's take a look at the details of this event together.

Please rewrite the following news event into a podcast dialogue:

{news_content}
"""

class BroadcastGenerator:
    def __init__(self, language="chinese", model_name="gemini-2.5-flash"):
        """初始化播客生成器"""
        # 保存语言参数
        self.language = language.lower()
        
        # 从.env文件加载环境变量
        load_dotenv()
        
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
    
    def generate_broadcast(self, news_content: str) -> str:
        """使用大模型生成播客对话"""
        # 根据语言参数选择不同的prompt
        if self.language == "english":
            prompt = broadcast_prompt_english.format(news_content=news_content)
        else:  # 默认使用中文prompt
            prompt = broadcast_prompt.format(news_content=news_content)
        
        try:
            response = self.model.generate_content(prompt)
            
            # 提取生成的文本
            if isinstance(response, dict) and "text" in response:
                return response["text"].strip()
            elif hasattr(response, 'text'):
                return response.text.strip()
            else:
                return str(response).strip()
        except Exception as e:
            print(f"播客生成失败: {e}")
            return f"播客生成失败: {str(e)}"
    
    def save_broadcast(self, broadcast_text: str, output_file: str = None) -> str:
        """保存生成的播客文本到文件"""
        if output_file is None:
            output_file = f"broadcast_txet.txt"
        
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(broadcast_text)
            return output_file
        except Exception as e:
            print(f"保存播客文本失败: {e}")
            return ""
    
    def process_article_to_broadcast(self, article_file: str, output_file: str = None) -> str:
        """将新闻文章转换为播客文本"""
        print(f"正在读取文章文件: {article_file}")
        
        # 读取文章内容
        news_content = self.read_article_file(article_file)
        if not news_content:
            return ""
        
        print("正在生成播客对话...")
        
        # 生成播客对话
        broadcast_text = self.generate_broadcast(news_content)
        
        if not broadcast_text or "生成失败" in broadcast_text:
            print("播客生成失败")
            return ""
        
        print("正在保存播客文本...")
        
        # 保存播客文本
        output_path = self.save_broadcast(broadcast_text, output_file)
        
        return output_path

def main():
    """主函数"""
    # 初始化播客生成器
    generator = BroadcastGenerator(model_name="gemini-2.5-flash")
    
    # 查找generated_article文件
    article_files = [f for f in os.listdir('.') if f.startswith('generated_article') and f.endswith('.txt')]
    
    if not article_files:
        print("错误：未找到generated_article文件")
        print("请先运行article_generator.py生成新闻文章")
        sys.exit(1)
    
    # 使用最新的文章文件
    article_file = sorted(article_files)[-1]
    print(f"找到文章文件: {article_file}")
    
    # 生成播客文本
    output_file = generator.process_article_to_broadcast(article_file)
    
    if output_file:
        print(f"\n播客文本生成完成！")
        print(f"输出文件：{output_file}")
        
        # 输出生成的播客内容
        print("\n" + "="*50)
        print("生成的播客对话内容：")
        print("="*50)
        try:
            with open(output_file, 'r', encoding='utf-8') as f:
                print(f.read())
        except Exception as e:
            print(f"读取输出文件失败: {e}")
    else:
        print("播客生成失败")

if __name__ == "__main__":
    main()
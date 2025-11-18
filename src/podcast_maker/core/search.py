import asyncio
import concurrent.futures
from typing import List, Dict
from tavily import TavilyClient
import sys
import os
from dotenv import load_dotenv

# 导入模型管理器
from podcast_maker.db.model_manager import model_manager

class NewsDeepSearch:
    def __init__(self, tavily_api_key: str, model_name="gemini-2.5-flash"):
        """初始化搜索客户端"""
        self.tavily_client = TavilyClient(api_key=tavily_api_key)
        load_dotenv()
        
        # 使用模型管理器获取模型实例
        self.model = model_manager.get_model(model_name)
        print(f"新闻搜索器已初始化，使用模型：{model_name}")
    

    def search_news(self, query: str, max_results: int = 5) -> List[Dict]:
        """使用Tavily搜索新闻"""
        try:
            response = self.tavily_client.search(
                query=query,
                topic='general',
                country='china',
                max_results=max_results,
                include_raw_content='text'
            )
            return response
        except Exception as e:
            print(f"搜索失败 '{query}': {e}")
            return []
    
    def summarize_with_model(self, content: str, original_question: str) -> str:
        """使用指定模型对内容进行总结"""
        summarize_prompt = f"""
        请总结以下内容，只保留与主题相关的信息：
        
        主题：{original_question}
        
        内容：
        {content}
        
        要求：
        1. 只总结与主题相关的内容
        2. 保持客观和准确，不要做任何解释
        3. 如果内容与主题没有任何相关性，请返回"无关"
        """
        
        try:
            response = self.model.generate_content(summarize_prompt)
            
            # 提取生成的文本
            if isinstance(response, dict) and "text" in response:
                return response["text"].strip()
            elif hasattr(response, 'text'):
                return response.text.strip()
            else:
                return str(response).strip()
        except Exception as e:
            print(f"总结失败: {e}")
            return ""
    
    def process_search_result(self, result: Dict, original_question: str) -> Dict:
        """处理单个搜索结果"""
        content = result['raw_content']
        if content is None:
            return {
                'title': result.get('title', ''),
                'summary': '',
                'original_content': ''
            }

        summary = self.summarize_with_model(content, original_question)
        
        return {
            'title': result.get('title', ''),
            'summary': summary,
            'original_content': content
        }
    
    def deep_search(self, user_question: str) -> Dict:
        """执行深度搜索"""
        print(f"开始搜索: {user_question}")
        
        # 直接搜索原始问题
        print("正在搜索新闻...")
        search_results = self.search_news(user_question, max_results=5)
        print(f"search_results是:{search_results}")
        if not search_results:
            print("未找到相关新闻")
            sys.exit(1)

        all_results = search_results['results']
        
        # 并行总结所有结果
        print("正在总结搜索结果...")
        processed_results = []
        # 创建一个线程池执行器，最多同时运行5个工作线程
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            # 对 all_results 中的每个搜索结果，提交一个任务到线程池
            # 任务是调用 self.process_search_result 方法，传入搜索结果和用户问题
            # 字典的键是Future对象（代表异步任务），值是对应的原始搜索结果
            summary_futures = {executor.submit(self.process_search_result, result, user_question): result for result in all_results}
            # 遍历已完成的Future对象
            # as_completed 会按照任务完成的顺序（而非提交顺序）返回Future对象
            for future in concurrent.futures.as_completed(summary_futures):
                try:
                    processed_result = future.result()
                    if processed_result is not None:  # 确保结果不为None
                        processed_results.append(processed_result)
                except Exception as e:
                    print(f"总结失败: {e}")
        
        return {
            'original_question': user_question,
            'results': processed_results,
            'total_results': len(processed_results)
        }
    
    def save_results_to_file(self, search_results: Dict, filename: str = None) -> str:
        """将搜索结果保存到文件"""
        if filename is None:
            filename = f"news_search.txt"
        
        with open(filename, 'w', encoding='utf-8') as f:
            
            f.write(f"新闻事件: {search_results['original_question']}\n\n")
            i=1
            for result in search_results['results']:
                if result['summary']:
                    f.write(f"结果 {i}:\n")
                    # 先处理换行符，再写入f-string
                    summary_text = result['summary'].replace('\n', '')
                    f.write(f"{summary_text}\n\n")
                    i+=1

        return filename

def main():
    """主函数"""
    # 从.env文件加载环境变量
    load_dotenv()
    
    # 从环境变量获取API密钥
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    
    # 检查API密钥是否存在
    if not TAVILY_API_KEY:
        print("错误：未找到TAVILY_API_KEY环境变量")
        sys.exit(1)
    if not GEMINI_API_KEY:
        print("错误：未找到GEMINI_API_KEY环境变量")
        sys.exit(1)
    
    # 初始化搜索器
    searcher = NewsDeepSearch(TAVILY_API_KEY)
    
    # 获取用户输入
    #user_question = "深圳一女子地铁拒安检殴打安检员"
    user_question = "上海地铁九号线拆除座位"
    
    # 执行深度搜索
    results = searcher.deep_search(user_question)
    
    # 保存结果到文件
    output_file = searcher.save_results_to_file(results)
    print(f"\n搜索完成！结果已保存到: {output_file}")
    print(f"共找到 {results['total_results']} 个相关结果")

if __name__ == "__main__":
    main()

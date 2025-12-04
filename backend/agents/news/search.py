import asyncio
import concurrent.futures
from typing import List, Dict
from tavily import TavilyClient
import sys
import os

# 导入模型管理器
from backend.models.model_manager import model_manager

class NewsDeepSearch:
    def __init__(self, tavily_api_key: str, model_name="gemini-2.5-flash"):
        """初始化搜索客户端"""
        self.tavily_client = TavilyClient(api_key=tavily_api_key)
        
        # 使用模型管理器获取模型实例
        self.model = model_manager.get_model(model_name)
        print(f"新闻搜索器已初始化，使用模型：{model_name}")
    

    def search_news(self, query: str, max_results: int = 3) -> List[Dict]:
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
    
    async def stream_summarize_with_model(self, content: str, original_question: str):
        """使用指定模型流式对内容进行总结"""
        summarize_prompt = f"""
        根据给定主题，请总结以下内容：
        
        主题：{original_question}
        
        内容：
        {content}
        
        要求：
        1. 删除与主题完全无关的内容，只保留与主题有一定关系的内容
        2. 保持客观和准确，不要做任何解释
        3. 如果内容与主题没有任何相关性，请返回"无关"
        """
        
        try:
            async for token in self.model.stream_generate_content(summarize_prompt):
                if token:
                    yield token
        except Exception as e:
            print(f"总结失败: {e}")
            yield ""
    
    async def process_search_result(self, result: Dict, original_question: str) -> Dict:
        """处理单个搜索结果"""
        content = result['raw_content']
        if content is None:
            return {
                'title': result.get('title', ''),
                'summary': '',
                'original_content': ''
            }

        # 使用流式生成，然后收集结果
        summary = ""
        async for token in self.stream_summarize_with_model(content, original_question):
            summary += token
        
        return {
            'title': result.get('title', ''),
            'url': result.get('url', ''),
            'summary': summary,
            'original_content': content
        }
    
    async def deep_search(self, user_question: str) -> Dict:
        """执行深度搜索"""
        print(f"开始搜索: {user_question}")
        
        # 直接搜索原始问题
        print("正在搜索新闻...")
        # Tavily search is synchronous, so we run it in a thread
        search_results = await asyncio.to_thread(self.search_news, user_question, max_results=3)
        print(f"search_results是:{search_results}")
        if not search_results:
            print("未找到相关新闻")
            sys.exit(1)

        all_results = search_results['results']
        
        # 并行总结所有结果
        print("正在总结搜索结果...")
        processed_results = []
        
        tasks = [self.process_search_result(result, user_question) for result in all_results]
        processed_results = await asyncio.gather(*tasks)
        
        # Filter out None results if any
        processed_results = [r for r in processed_results if r is not None]
        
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


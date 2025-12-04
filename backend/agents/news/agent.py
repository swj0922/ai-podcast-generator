import asyncio
import os
from typing import AsyncGenerator, Dict, Any, Union
from backend.agents.base import PodcastAgent
from backend.agents.news.search import NewsDeepSearch
from backend.agents.news.article_generator import ArticleGenerator
from backend.agents.news.broadcast_generator import BroadcastGenerator
from backend.agents.news.news_evaluator import NewsEvaluator

class NewsAgent(PodcastAgent):

    def __init__(self, model_name: str):
        super().__init__(model_name)
        self.model_name = model_name # Store it for passing to sub-agents
        self.output_dir = "output"
        os.makedirs(self.output_dir, exist_ok=True)
        # 从settings_manager获取Tavily API密钥，移除环境变量依赖
        from backend.core.settings_manager import settings_manager
        ai_settings = settings_manager.get_ai_settings()
        self.tavily_api_key = ai_settings.get("tavily_api_key", "")


    async def run_streaming(self, topic: str, language: str) -> AsyncGenerator[Union[str, Dict[str, Any]], None]:
        """
        Run the news generation pipeline and yield events.
        Yields:
            Dict: Status updates {"type": "status", "text": "..."}
            str: Content tokens (for the script)
        """
        try:
            # --- Step 1: Search News ---
            yield {"type": "status", "text": "正在搜索新闻..."}
            
            # Create searcher instance
            searcher = NewsDeepSearch(self.tavily_api_key, self.model_name) 
            
            # Execute search
            search_results = await searcher.deep_search(topic)
            
            if not search_results or not search_results.get('results'):
                 raise Exception("新闻搜索失败或未找到相关结果")

            # Save search results
            text_dir = os.path.join(self.output_dir, "text")
            os.makedirs(text_dir, exist_ok=True)
            search_file = os.path.join(text_dir, "news_search.txt")
            searcher.save_results_to_file(search_results, search_file)

            # Extract and yield references
            references = []
            if search_results and 'results' in search_results:
                for res in search_results['results']:
                    if res.get('title') and res.get('url'):
                        references.append({
                            'title': res.get('title'),
                            'url': res.get('url')
                        })
            
            if references:
                yield {"type": "references", "data": references}

            # --- Step 2: Generate Article ---
            yield {"type": "status", "text": "正在生成新闻文章..."}
            
            article_generator = ArticleGenerator(model_name=self.model_name)
            article_file = os.path.join(text_dir, "generated_article.txt")
            
            # Run article generation
            output_path = await article_generator.process_news_file(search_file, article_file)
            
            if not output_path:
                raise Exception("文章生成失败")

            # --- Step 2.5: Evaluate and Refine ---
            yield {"type": "status", "text": "正在评估和优化文章..."}
            
            # We need to run the refinement loop.
            # This involves reading the file, checking it, potentially searching more, and rewriting.
            
            evaluator = NewsEvaluator(model_name=self.model_name, tavily_api_key=self.tavily_api_key)
            with open(output_path, 'r', encoding='utf-8') as f:
                current_article = f.read()
            
            refined_article = await evaluator.run_refinement_loop(current_article, topic)
            
            if refined_article != current_article:
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(refined_article)

            # --- Step 3: Generate Broadcast Script ---
            yield {"type": "status", "text": "正在生成播客脚本..."}
            
            broadcast_generator = BroadcastGenerator(language=language, model_name=self.model_name)
            news_content = broadcast_generator.read_article_file(output_path)
            
            if not news_content:
                 raise Exception("读取文章内容失败")

            # Stream the broadcast generation
            async for token in broadcast_generator.stream_generate_broadcast(news_content):
                if token:
                    yield token

        except Exception as e:
            yield {"type": "status", "text": f"发生错误: {str(e)}"}
            raise e



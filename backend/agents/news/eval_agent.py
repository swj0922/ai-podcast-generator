import json
import os
from typing import List, Dict, Tuple, Any
from backend.models.model_manager import model_manager
from backend.agents.news.search import NewsDeepSearch
from dotenv import load_dotenv

class NewsEvaluator:
    def __init__(self, model_name="gemini-2.5-flash", tavily_api_key=None):
        """初始化新闻评估Agent"""
        load_dotenv()
        self.model = model_manager.get_model(model_name)
        self.model_name = model_name
        
        if not tavily_api_key:
            tavily_api_key = os.getenv("TAVILY_API_KEY")
            
        self.searcher = NewsDeepSearch(tavily_api_key, model_name)
        print(f"新闻评估Agent已初始化，使用模型：{model_name}")

    def evaluate(self, article_text: str, topic: str) -> Tuple[bool, List[str]]:
        """
        评估文章是否需要补充内容
        返回: (是否满意, 需要补充的内容列表)
        """
        prompt = f"""
        你是一个专业的新闻编辑。请评估以下关于"{topic}"的新闻文章，判断是否缺少关键信息，或者是否有模糊不清需要进一步查证的地方。

        当前文章内容：
        {article_text}

        请严格按照以下JSON格式输出评估结果：
        {{
            "satisfied": true/false,  // 如果文章内容完整、逻辑清晰，无需补充，则为true；否则为false
            "missing_info": [         // 如果satisfied为false，请列出需要补充的具体问题或搜索关键词（最多3个）。如果satisfied为true，此列表为空
                "问题1",
                "问题2"
            ],
            "reason": "判断理由"
        }}
        
        注意：
        1. 不要过于吹毛求疵，如果主要事实清楚，就认为满意。
        2. 只有当确实缺少关键的Who, What, When, Where, Why, How或者存在明显的事实模糊时才提出补充。
        3. missing_info应该是具体的搜索查询词，方便后续进行搜索。
        """
        
        try:
            print(f"正在评估文章质量...")
            response_text = ""
            # 这里的stream_generate_content返回的是生成器，我们需要拼接完整结果
            for token in self.model.stream_generate_content(prompt, temperature=0.1): # 低温以获得更稳定的JSON
                if token:
                    response_text += token
            
            # 清理可能的markdown标记
            response_text = response_text.replace("```json", "").replace("```", "").strip()
            
            result = json.loads(response_text)
            return result.get("satisfied", True), result.get("missing_info", [])
            
        except Exception as e:
            print(f"评估过程出错: {e}")
            # 出错时默认满意，避免死循环
            return True, []

    def refine(self, current_article: str, new_info: List[Dict]) -> str:
        """
        根据新搜索到的信息优化文章
        """
        new_info_text = ""
        for item in new_info:
            new_info_text += f"- {item.get('title', '')}: {item.get('summary', '')}\n"
            
        prompt = f"""
        你是一个专业的新闻撰稿人。请根据补充的信息，对原有的新闻文章进行修订和完善。

        原文章：
        {current_article}

        补充信息：
        {new_info_text}

        要求：
        1. 将补充信息自然地融入到文章中。
        2. 修正原文章中可能存在的模糊或不准确之处。
        3. 保持文章结构的连贯性和新闻的客观性。
        4. 如果补充信息与原文章冲突，以补充信息为准（假设它是最新的）。
        5. 直接输出修订后的完整文章，不要包含任何解释性文字。
        """
        
        try:
            print(f"正在根据补充信息修订文章...")
            refined_article = ""
            for token in self.model.stream_generate_content(prompt, temperature=0.7):
                if token:
                    refined_article += token
            return refined_article
        except Exception as e:
            print(f"修订文章失败: {e}")
            return current_article

    def run_refinement_loop(self, initial_article: str, topic: str, max_iterations: int = 2, progress_callback=None) -> str:
        """
        运行评估-搜索-修订循环
        """
        current_article = initial_article
        
        for i in range(max_iterations):
            msg = f"评估循环 第 {i+1}/{max_iterations} 轮"
            print(f"\n--- {msg} ---")
            if progress_callback:
                progress_callback(msg)
            
            # 1. 评估
            if progress_callback:
                progress_callback(f"正在评估文章质量 (第 {i+1} 轮)...")
            satisfied, missing_info = self.evaluate(current_article, topic)
            
            if satisfied:
                print("评估Agent认为文章已完善，无需补充。")
                if progress_callback:
                    progress_callback("文章评估已通过，无需补充。")
                break
            
            if not missing_info:
                print("评估Agent未满意但未提供补充项，跳过。")
                if progress_callback:
                    progress_callback("评估未提供补充建议，跳过。")
                break
                
            print(f"评估Agent认为需要补充以下内容: {missing_info}")
            if progress_callback:
                progress_callback(f"发现缺失信息，准备搜索: {', '.join(missing_info[:2])}...")
            
            # 2. 搜索补充信息
            all_new_info = []
            for idx, query in enumerate(missing_info):
                print(f"正在搜索补充信息: {query}")
                if progress_callback:
                    progress_callback(f"正在搜索补充信息 ({idx+1}/{len(missing_info)}): {query}")
                
                # 使用NewsDeepSearch搜索
                # 注意：deep_search返回的是一个包含results列表的字典
                search_result = self.searcher.deep_search(query)
                if search_result and 'results' in search_result:
                    all_new_info.extend(search_result['results'])
            
            if not all_new_info:
                print("未搜索到有效的补充信息，停止循环。")
                if progress_callback:
                    progress_callback("未搜索到有效补充信息，停止优化。")
                break
                
            # 3. 修订文章
            if progress_callback:
                progress_callback("正在根据新信息修订文章...")
            current_article = self.refine(current_article, all_new_info)
            print("文章已修订。")
            
        return current_article

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
播客制作完整流水线
整合所有步骤：新闻搜索 -> 文章生成 -> 播客脚本 -> 语音合成 -> 音频转换
"""

import os
import time
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv

# 导入各个模块的核心类
import sys
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.agents.news.search import NewsDeepSearch
from backend.agents.news.article_generator import ArticleGenerator
from backend.agents.news.broadcast import BroadcastGenerator
from backend.services.tts_service import process_broadcast_to_speech
from backend.core.audio_utils import pcm_to_wav


class PodcastPipeline:
    """播客制作完整流水线"""
    
    def __init__(self, language='chinese'):
        """初始化流水线"""
        # 从.env文件加载环境变量
        #load_dotenv()
        
        # 获取模型名称
        self.model_name = os.getenv("MODEL_NAME", "gemini-2.5-flash")
            
        self.output_dir = "output"

        # 创建输出目录
        os.makedirs(self.output_dir, exist_ok=True)
        
        # 初始化各个组件
        self.searcher = None
        self.article_generator = None
        self.broadcast_generator = None
        
        print(f"播客制作流水线已初始化，输出目录：{self.output_dir}")
        print(f"使用的模型：{self.model_name}")
    
    def step1_search_news(self, topic: str) -> str:
        """步骤1：对选定话题进行新闻搜索"""
        print("\n" + "="*50)
        print(f"步骤1：搜索新闻 - {topic}")
        print("="*50)
        
        try:
            from dotenv import load_dotenv
            load_dotenv()
            
            tavily_api_key = os.getenv("TAVILY_API_KEY")
            if not tavily_api_key:
                print("错误：未找到TAVILY_API_KEY环境变量")
                return ""
            
            # 初始化搜索器
            if not self.searcher:
                self.searcher = NewsDeepSearch(tavily_api_key, self.model_name)
            
            # 执行搜索
            search_results = self.searcher.deep_search(topic)
            
            # 保存搜索结果
            text_dir = os.path.join(self.output_dir, "text")
            os.makedirs(text_dir, exist_ok=True)
            search_file = os.path.join(text_dir, "news_search.txt")
            self.searcher.save_results_to_file(search_results, search_file)
            
            print(f"搜索完成，共找到 {search_results['total_results']} 个结果")
            print(f"搜索结果已保存到：{search_file}")
            
            return search_file
            
        except Exception as e:
            print(f"新闻搜索失败: {e}")
            return ""
    
    def step2_generate_article(self, search_file: str, topic: str = "", progress_callback=None) -> str:
        """步骤2：将搜索结果生成新闻文章，并进行评估优化"""
        print("\n" + "="*50)
        print("步骤2：生成新闻文章")
        print("="*50)
        
        try:
            # 初始化文章生成器
            if not self.article_generator:
                self.article_generator = ArticleGenerator(model_name=self.model_name)
            
            # 生成初始文章
            text_dir = os.path.join(self.output_dir, "text")
            os.makedirs(text_dir, exist_ok=True)
            article_file = os.path.join(text_dir, "generated_article.txt")
            output_path = self.article_generator.process_news_file(search_file, article_file)
            
            if output_path:
                print(f"初始文章生成完成：{output_path}")
                
                # --- 新增：评估与优化流程 ---
                if topic:
                    print("\n正在启动评估优化流程...")
                    if progress_callback:
                        progress_callback(30, "正在启动智能评估优化流程...")
                        
                    try:
                        from backend.agents.news.eval_agent import NewsEvaluator
                        evaluator = NewsEvaluator(model_name=self.model_name)
                        
                        # 读取当前文章内容
                        with open(output_path, 'r', encoding='utf-8') as f:
                            current_article = f.read()
                        
                        # 定义内部回调，用于将评估代理的文本消息转换为进度更新
                        def eval_callback(msg):
                            print(f"Eval Agent: {msg}")
                            if progress_callback:
                                # 保持在30-50%的进度范围内波动，或者只是更新消息
                                progress_callback(None, f"智能优化中: {msg}")

                        # 运行优化循环
                        refined_article = evaluator.run_refinement_loop(current_article, topic, progress_callback=eval_callback)
                        
                        # 如果文章有变化，保存回去
                        if refined_article != current_article:
                            print("文章已优化，正在保存...")
                            if progress_callback:
                                progress_callback(50, "文章优化完成，正在保存...")
                            with open(output_path, 'w', encoding='utf-8') as f:
                                f.write(refined_article)
                            print(f"优化后的文章已保存：{output_path}")
                        else:
                            print("文章无需优化或优化未产生变化。")
                            if progress_callback:
                                progress_callback(50, "文章评估完成，无需额外优化。")
                            
                    except Exception as eval_e:
                        print(f"评估优化流程出错（不影响主流程）: {eval_e}")
                        if progress_callback:
                            progress_callback(None, f"评估流程警告: {str(eval_e)}")
                # ---------------------------
                
                return output_path
            else:
                print("文章生成失败")
                return ""
                
        except Exception as e:
            print(f"文章生成失败: {e}")
            return ""
    
    def step3_generate_broadcast_streaming(self, article_file: str, language: str):
        """步骤3：将新闻文章转换为播客脚本（流式生成）"""
        try:
            # 初始化播客生成器
            if not self.broadcast_generator:
                self.broadcast_generator = BroadcastGenerator(language=language, model_name=self.model_name)
            
            # 读取文章内容
            news_content = self.broadcast_generator.read_article_file(article_file)
            if not news_content:
                return
            
            # 流式生成播客脚本
            for token in self.broadcast_generator.stream_generate_broadcast(news_content):
                yield token
                
        except Exception as e:
            print(f"播客脚本生成失败: {e}")
            yield f"播客脚本生成失败: {str(e)}"
    
    def step4_generate_voice(self, broadcast_file: str) -> str:
        """步骤4：将播客脚本转换为语音"""
        print("\n" + "="*50)
        print("步骤4：生成语音")
        print("="*50)
        
        try:
            # 创建音频输出目录
            audio_dir = os.path.join(self.output_dir, "audio")
            
            # 生成语音
            audio_file = process_broadcast_to_speech(broadcast_file, audio_dir)
            
            if audio_file:
                print(f"语音生成完成：{audio_file}")
                return audio_file
            else:
                print("语音生成失败")
                return ""
                
        except Exception as e:
            print(f"语音生成失败: {e}")
            return ""
    
    def step5_convert_audio(self, pcm_file: str) -> str:
        """步骤5：转换音频格式（PCM -> MP3）"""
        print("\n" + "="*50)
        print("步骤5：转换音频格式")
        print("="*50)
        
        try:
            # 生成wav文件路径
            wav_file = pcm_file.replace('.pcm', '.wav')
            
            # 转换音频格式
            pcm_to_wav(
                pcm_file=pcm_file,
                wav_file=wav_file,
                sample_rate=24000,
                bit_depth=16,
                channels=1
            )
            
            print(f"音频转换完成：{wav_file}")
            return wav_file
            
        except Exception as e:
            print(f"音频转换失败: {e}")
            return ""
    
    def broadcast_pipeline(self, specific_topic: str = None, language: str = 'english', include_audio: bool = True, progress_callback=None) -> Dict[str, str]:
        """运行播客制作流水线

        当 include_audio=False 时，仅执行到生成播客脚本，不进行语音合成与音频转换。
        progress_callback: 用于报告进度的回调函数，接收 (progress, message) 参数
        """
        print("\n" + "="*60)
        print("🎙️  播客制作完整流水线启动  🎙️")
        print("="*60)
        
        # 记录流水线开始时间
        start_time = time.time()
        
        results = {
            'hot_topics_file': '',
            'search_file': '',
            'article_file': '',
            'broadcast_file': '',
            'audio_file': '',
            'final_audio': ''
        }
        
        try:
            # 步骤1：搜索新闻
            search_file = self.step1_search_news(specific_topic)
            if not search_file:
                print("❌ 新闻搜索失败，流水线终止")
                return results
            
            results['search_file'] = search_file
            
            # 步骤2：生成文章
            article_file = self.step2_generate_article(search_file, topic=specific_topic, progress_callback=progress_callback)
            if not article_file:
                print("❌ 文章生成失败，流水线终止")
                return results
            
            results['article_file'] = article_file
            
            # 步骤3：生成播客脚本（使用流式生成）
            if not self.broadcast_generator:
                self.broadcast_generator = BroadcastGenerator(language=language, model_name=self.model_name)
            
            news_content = self.broadcast_generator.read_article_file(article_file)
            if not news_content:
                print("❌ 读取文章文件失败，流水线终止")
                return results
            
            # 使用流式生成，然后收集结果
            script_text = "".join(self.broadcast_generator.stream_generate_broadcast(news_content))
            
            if not script_text or "生成失败" in script_text:
                print("❌ 播客脚本生成失败，流水线终止")
                return results
            
            # 保存脚本
            text_dir = os.path.join(self.output_dir, "text")
            os.makedirs(text_dir, exist_ok=True)
            broadcast_file = os.path.join(text_dir, "broadcast_script.txt")
            self.broadcast_generator.save_broadcast(script_text, broadcast_file)
            
            results['broadcast_file'] = broadcast_file
            
            # 如果不需要音频，直接返回脚本结果
            if not include_audio:
                duration = time.time() - start_time
                print("\n" + "="*60)
                print("🎉 播客脚本生成完成！")
                print("="*60)
                print(f"📁 输出目录：{self.output_dir}")
                print(f"📝 脚本文件：{results['broadcast_file']}")
                print(f"⏱️  总耗时：{duration:.2f} 秒")
                print("="*60)
                return results

            # 步骤4：生成语音
            audio_file = self.step4_generate_voice(broadcast_file)
            if not audio_file:
                print("❌ 语音生成失败，流水线终止")
                return results
            
            results['audio_file'] = audio_file
            
            # 步骤5：转换音频格式
            final_audio = self.step5_convert_audio(audio_file)
            if not final_audio:
                print("❌ 音频转换失败，但PCM文件已生成")
                results['final_audio'] = audio_file
            else:
                results['final_audio'] = final_audio
            
            # 记录流水线完成时间
            duration = time.time() - start_time
            
            # 流水线完成
            print("\n" + "="*60)
            print("🎉 播客制作流水线完成！")
            print("="*60)
            print(f"📁 输出目录：{self.output_dir}")
            print(f"🎵 最终音频：{results['final_audio']}")
            print(f"⏱️  总耗时：{duration:.2f} 秒")
            print("="*60)
            
            return results
            
        except Exception as e:
            print(f"❌ 流水线执行出错: {e}")
            return results
    

if __name__ == "__main__":
    # 从.env文件加载环境变量
    load_dotenv()
    
    # 获取模型名称
    model_name = os.getenv("MODEL_NAME", "gemini-2.5-flash")
    
    # 示例用法
    pipeline = PodcastPipeline(language='english')
    
    # 执行播客制作流水线
    result = pipeline.broadcast_pipeline(
        specific_topic="人工智能的最新发展",
        language='english'
    )
    
    print("\n播客制作完成！")
    print(f"搜索结果文件：{result.get('search_file')}")
    print(f"文章文件：{result.get('article_file')}")
    print(f"播客脚本文件：{result.get('broadcast_file')}")
    print(f"音频文件：{result.get('audio_file')}")
    print(f"最终文件：{result.get('final_audio')}")

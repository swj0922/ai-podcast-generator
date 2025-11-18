#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
播客制作完整流水线
整合所有步骤：新闻搜索 -> 文章生成 -> 播客脚本 -> 语音合成 -> 音频转换
"""

import os
import sys
import time
from datetime import datetime
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv

# 导入各个模块的核心类
from podcast_maker.core.search import NewsDeepSearch
from podcast_maker.core.gen_text import ArticleGenerator
from podcast_maker.core.broadcast import BroadcastGenerator
from podcast_maker.tts.voice import process_broadcast_to_speech
from podcast_maker.audio.pcmtomp3 import pcm_to_mp3

# 导入Prometheus监控模块
try:
    from podcast_maker.monitoring.prometheus import monitor_pipeline_step, monitor_function_usage, metrics
    PROMETHEUS_AVAILABLE = True
except ImportError:
    print("警告：未找到prometheus_metrics模块，监控功能将不可用")
    PROMETHEUS_AVAILABLE = False


class PodcastPipeline:
    """播客制作完整流水线"""
    
    def __init__(self, language='english'):
        """初始化流水线"""
        # 从.env文件加载环境变量
        #load_dotenv()
        
        # 获取模型名称
        self.model_name = os.getenv("MODEL_NAME", "gemini-2.5-flash")
            
        self.output_dir = os.path.join("data", "output")

        # 创建输出目录
        os.makedirs(self.output_dir, exist_ok=True)
        
        # 初始化各个组件
        self.searcher = None
        self.article_generator = None
        self.broadcast_generator = None
        
        print(f"播客制作流水线已初始化，输出目录：{self.output_dir}")
        print(f"使用的模型：{self.model_name}")
    
    @monitor_pipeline_step('search_news') if PROMETHEUS_AVAILABLE else lambda func: func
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
    
    @monitor_pipeline_step('generate_article') if PROMETHEUS_AVAILABLE else lambda func: func
    def step2_generate_article(self, search_file: str) -> str:
        """步骤2：将搜索结果生成新闻文章"""
        print("\n" + "="*50)
        print("步骤2：生成新闻文章")
        print("="*50)
        
        try:
            # 初始化文章生成器
            if not self.article_generator:
                self.article_generator = ArticleGenerator(model_name=self.model_name)
            
            # 生成文章
            text_dir = os.path.join(self.output_dir, "text")
            os.makedirs(text_dir, exist_ok=True)
            article_file = os.path.join(text_dir, "generated_article.txt")
            output_path = self.article_generator.process_news_file(search_file, article_file)
            
            if output_path:
                print(f"文章生成完成：{output_path}")
                
                # 记录文章内容长度
                if PROMETHEUS_AVAILABLE:
                    try:
                        with open(output_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            characters = len(content)
                            words = len(content.split())
                            metrics.record_content_length('article', characters, words)
                    except Exception as e:
                        print(f"记录文章长度指标失败: {e}")
                
                return output_path
            else:
                print("文章生成失败")
                return ""
                
        except Exception as e:
            print(f"文章生成失败: {e}")
            return ""
    
    @monitor_pipeline_step('generate_broadcast') if PROMETHEUS_AVAILABLE else lambda func: func
    def step3_generate_broadcast(self, article_file: str, language: str) -> str:
        """步骤3：将新闻文章转换为播客脚本"""
        print("\n" + "="*50)
        print("步骤3：生成播客脚本")
        print("="*50)
        
        try:
            # 初始化播客生成器
            if not self.broadcast_generator:
                self.broadcast_generator = BroadcastGenerator(language=language, model_name=self.model_name)
            
            # 生成播客脚本
            text_dir = os.path.join(self.output_dir, "text")
            os.makedirs(text_dir, exist_ok=True)
            broadcast_file = os.path.join(text_dir, "broadcast_script.txt")
            output_path = self.broadcast_generator.process_article_to_broadcast(article_file, broadcast_file)
            
            if output_path:
                print(f"播客脚本生成完成：{output_path}")
                
                # 记录播客脚本内容长度
                if PROMETHEUS_AVAILABLE:
                    try:
                        with open(output_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            characters = len(content)
                            words = len(content.split())
                            metrics.record_content_length('broadcast_script', characters, words)
                    except Exception as e:
                        print(f"记录播客脚本长度指标失败: {e}")
                
                return output_path
            else:
                print("播客脚本生成失败")
                return ""
                
        except Exception as e:
            print(f"播客脚本生成失败: {e}")
            return ""
    
    @monitor_pipeline_step('generate_voice') if PROMETHEUS_AVAILABLE else lambda func: func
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
    
    @monitor_pipeline_step('convert_audio') if PROMETHEUS_AVAILABLE else lambda func: func
    def step5_convert_audio(self, pcm_file: str) -> str:
        """步骤5：转换音频格式（PCM -> MP3）"""
        print("\n" + "="*50)
        print("步骤5：转换音频格式")
        print("="*50)
        
        try:
            '''
            # 生成WAV文件路径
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
            '''
            # 生成mp3文件路径
            mp3_file = pcm_file.replace('.pcm', '.mp3')
            
            # 转换音频格式
            pcm_to_mp3(
                pcm_file=pcm_file,
                mp3_file=mp3_file,
                sample_rate=24000,
                bit_depth=16,
                channels=1
            )
            
            print(f"音频转换完成：{mp3_file}")
            return mp3_file
            
        except Exception as e:
            print(f"音频转换失败: {e}")
            return ""
    
    @monitor_function_usage('broadcast_pipeline') if PROMETHEUS_AVAILABLE else lambda func: func
    def broadcast_pipeline(self, specific_topic: str = None, language: str = 'english') -> Dict[str, str]:
        """运行完整的播客制作流水线"""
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
            article_file = self.step2_generate_article(search_file)
            if not article_file:
                print("❌ 文章生成失败，流水线终止")
                return results
            
            results['article_file'] = article_file
            
            # 步骤3：生成播客脚本
            broadcast_file = self.step3_generate_broadcast(article_file, language)
            if not broadcast_file:
                print("❌ 播客脚本生成失败，流水线终止")
                return results
            
            results['broadcast_file'] = broadcast_file
            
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
            if PROMETHEUS_AVAILABLE:
                try:
                    metrics.record_pipeline_duration(language, duration)
                except Exception as e:
                    print(f"记录流水线耗时指标失败: {e}")
            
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
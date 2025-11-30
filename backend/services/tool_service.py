import os
import json
import time
import asyncio
from typing import Dict, Any, AsyncGenerator, Optional

from backend.agents.news.pipeline import PodcastPipeline
from backend.integrations.toutiao import get_hot_topic
from backend.integrations.buzzsprout import upload_episode_to_buzzsprout
from backend.repositories.script_repository import script_manager
from backend.core.settings_manager import settings_manager
from backend.core.utils import select_voice_name
from backend.agents.similarity_checker import check_similarity, store_script_to_vector_db
from backend.agents.base import get_agent_and_voice
from backend.models.model_manager import model_manager

get_hot_topic_declaration = {
    "name": "get_hot_topic",
    "description": "获取热搜版的热点话题",
    "parameters": {
        "type": "object",
        "properties": {
            "num": {
                "type": "integer",
                "description": "需要获取多少个热点话题",
            },
        },
        "required": ["num"],
    },
}

generate_podcast_declaration = {
    "name": "generate_podcast",
    "description": "用于生成播客文本，涉及的播客类型有：新闻，笑话，睡前格式，科普",
    "parameters": {
        "type": "object",
        "properties": {
            "topic": {"type": "string", "description": "文本主题"},
            "language": {"type": "string", "enum": ["english", "chinese"], "description": "播客语言", "default": "chinese"}
        },
        "required": ["language"]
    }
}

synthesize_audio_declaration = {
    "name": "synthesize_audio",
    "description": "将播客脚本合成为音频",
    "parameters": {
        "type": "object",
        "properties": {
            "script_text": {"type": "string", "description": "要合成为音频的播客脚本内容"}
        },
        "required": ["script_text"]
    }
}

upload_voice_declaration = {
    "name": "upload_voice",
    "description": "将生成好的播客上传到播客平台",
    "parameters": {
        "type": "object",
        "properties": {
            "title": {
                "type": "string",
                "description": "播客的标题",
            }
        },
        "required": ["title"],
    },
}

tools = [get_hot_topic_declaration, upload_voice_declaration, generate_podcast_declaration, synthesize_audio_declaration]

class ToolService:
    """工具服务，封装API中使用的各种工具逻辑"""

    def __init__(self):
        self.pipeline = PodcastPipeline()

    async def execute_tool(self, tool_name: str, tool_args: Dict[str, Any], session_id: str) -> AsyncGenerator[str, None]:
        """执行工具并流式返回结果"""
        
        print(f"🔧 [ToolService] 执行工具: {tool_name}, 参数: {tool_args}")

        if tool_name == "get_hot_topic":
            async for event in self._handle_get_hot_topic(tool_args, session_id):
                yield event
        
        elif tool_name == "upload_voice":
            async for event in self._handle_upload_voice(tool_args, session_id):
                yield event
        
        elif tool_name == "generate_podcast":
            async for event in self._handle_generate_podcast(tool_args, session_id):
                yield event
        
        elif tool_name == "synthesize_audio":
            async for event in self._handle_synthesize_audio(tool_args, session_id):
                yield event
        
        else:
            # 未知工具，尝试作为普通函数调用（如果需要扩展）
            yield self._create_error_event(f"未知工具: {tool_name}")

    def _create_event(self, event_type: str, data: Dict[str, Any]) -> str:
        """创建SSE事件字符串"""
        return f"data: {json.dumps(dict(type=event_type, **data))}\n\n"

    def _create_status_event(self, text: str, session_id: str = None) -> str:
        return self._create_event("status", {"text": text, "session_id": session_id})

    def _create_token_event(self, text: str, session_id: str = None) -> str:
        return self._create_event("token", {"text": text, "session_id": session_id})
    
    def _create_error_event(self, error: str) -> str:
        return self._create_event("error", {"text": error})

    async def _handle_get_hot_topic(self, args: Dict[str, Any], session_id: str):
        yield self._create_status_event("正在获取热点话题...", session_id)
        
        try:
            num = args.get("num", 5)
            # get_hot_topic is synchronous, run in thread if needed, but it's likely fast enough or IO bound
            result = await asyncio.to_thread(get_hot_topic, num=num)
            
            tool_result_text = f"获取到热点话题：{result}"
            yield self._create_token_event(tool_result_text, session_id)
            yield self._create_event("result", {"text": tool_result_text})
            
        except Exception as e:
            yield self._create_error_event(f"获取热点话题失败: {str(e)}")

    async def _handle_upload_voice(self, args: Dict[str, Any], session_id: str):
        yield self._create_status_event("正在上传播客...", session_id)
        
        try:
            title = args.get("title", "")
            if not title:
                raise ValueError("缺少必需的参数: title")
            
            result = await asyncio.to_thread(upload_episode_to_buzzsprout, title=title)
            
            tool_result_text = f"已上传播客：{result}"
            yield self._create_token_event(tool_result_text, session_id)
            yield self._create_event("result", {"text": tool_result_text})
            
        except Exception as e:
            yield self._create_error_event(f"上传播客失败: {str(e)}")

    async def _handle_generate_podcast(self, args: Dict[str, Any], session_id: str):
        topic = args.get("topic")
        podcast_type = args.get("type", "science")
        language = args.get("language", "chinese")
        
        # 规范化 podcast_type
        allowed_types = {"news", "jokes", "bedtime", "science"}
        if podcast_type not in allowed_types:
            podcast_type = "science"

        yield self._create_status_event("正在生成播客脚本...", session_id)

        if podcast_type == "news":
            async for event in self._generate_news_podcast(topic, language, session_id):
                yield event
        else:
            async for event in self._generate_agent_podcast(podcast_type, topic, language, session_id):
                yield event

    async def _generate_news_podcast(self, topic: str, language: str, session_id: str):
        try:
            # 步骤1：搜索新闻
            yield self._create_status_event("正在搜索新闻...", session_id)
            search_file = await asyncio.to_thread(self.pipeline.step1_search_news, topic)
            if not search_file:
                yield self._create_error_event("新闻搜索失败")
                return

            # 步骤2：生成文章
            yield self._create_status_event("正在生成新闻文章...", session_id)
            article_file = await asyncio.to_thread(self.pipeline.step2_generate_article, search_file, topic)
            if not article_file:
                yield self._create_error_event("文章生成失败")
                return

            # 步骤3：流式生成播客脚本
            yield self._create_status_event("正在生成播客脚本...", session_id)
            
            script_text = ""
            # step3 returns a generator, iterate it
            for token in self.pipeline.step3_generate_broadcast_streaming(article_file, language):
                if token:
                    script_text += token
                    yield self._create_token_event(token, session_id)
            
            # 后续处理（保存、查重）
            async for event in self._process_generated_script(script_text, "news", topic, language, session_id):
                yield event

        except Exception as e:
            yield self._create_error_event(f"新闻播客生成失败: {str(e)}")

    async def _generate_agent_podcast(self, agent_type: str, topic: str, language: str, session_id: str):
        try:
            print(f"创建{agent_type}代理，主题: {topic}, 语言: {language}")
            ai_settings = settings_manager.get_ai_settings()
            model_name = ai_settings.get("model") or os.getenv("MODEL_NAME", "gemini-2.5-flash")
            
            agent, voice_name, filename_prefix = get_agent_and_voice(agent_type, model_name)
            
            # agent.run_streaming 是一个生成器
            gen = agent.run_streaming(topic, language)
            
            script_text = ""
            print(f"开始流式生成{agent_type}内容")
            script_text = ""
            print(f"开始流式生成{agent_type}内容")
            for item in gen:
                if isinstance(item, dict):
                    # Structured event (e.g. from BedtimeAgent)
                    msg_type = item.get("type")
                    text = item.get("text", "")
                    
                    if msg_type == "status":
                        yield self._create_status_event(text, session_id)
                    elif msg_type == "content":
                        # Use script_text if provided (clean text), otherwise use text (display text)
                        clean_text = item.get("script_text", text)
                        if clean_text:
                            script_text += clean_text
                        
                        # Send display text to frontend
                        if text:
                            yield self._create_token_event(text, session_id)
                    elif msg_type == "save_episode":
                        # Save individual episode
                        try:
                            episode_title = item.get("title", f"{topic} - Episode")
                            episode_content = item.get("content", "")
                            episode_topic = item.get("topic", topic)
                            
                            if episode_content:
                                script_manager.save_script(
                                    script_type=agent_type,
                                    topic=episode_topic,  # Use episode_topic instead of episode_title
                                    script_content=episode_content,
                                    script_path=None,
                                    language=language
                                )
                                print(f"✅ [ToolService] Saved episode: {episode_topic}")
                        except Exception as e:
                            print(f"❌ [ToolService] Failed to save episode: {e}")
                            
                else:
                    # Legacy string event (e.g. from other agents)
                    tok = item
                    if tok:
                        script_text += tok
                        yield self._create_token_event(tok, session_id)
            
            # 后续处理 - 对于bedtime类型，跳过完整脚本保存，因为每集已单独保存
            if agent_type != "bedtime":
                async for event in self._process_generated_script(script_text, filename_prefix, topic, language, session_id):
                    yield event
            else:
                # For bedtime stories, just send a completion event
                yield self._create_event("result", {"audio": None, "script": None})

        except Exception as e:
            yield self._create_error_event(f"{agent_type}播客生成失败: {str(e)}")

    async def _process_generated_script(self, script_text: str, podcast_type: str, topic: str, language: str, session_id: str):
        """处理生成的脚本：查重、保存、返回结果"""
        ts = time.strftime("%Y%m%d_%H%M%S")
        out_dir = os.path.join("output", "text")
        os.makedirs(out_dir, exist_ok=True)
        script_filename = f"{ts}_{podcast_type}_broadcast_script.txt"
        script_path = os.path.join(out_dir, script_filename)

        allowed_check_types = {"jokes", "science"}
        should_check = podcast_type in allowed_check_types

        if not should_check:
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(script_text.strip())
            script_abs_path = os.path.abspath(script_path)

            await asyncio.to_thread(
                store_script_to_vector_db,
                script_text=script_text.strip(),
                podcast_type=podcast_type,
                topic=topic,
                script_path=script_abs_path
            )

            try:
                script_manager.save_script(
                    script_type=podcast_type,
                    topic=topic or f"{podcast_type}播客",
                    script_content=script_text.strip(),
                    script_path=script_abs_path,
                    language=language
                )
            except Exception as e:
                print(f"⚠️ 保存脚本到数据库失败: {e}")

            yield self._create_event("result", {"audio": None, "script": script_abs_path})
            return

        yield self._create_status_event("正在检测内容相似度...", session_id)

        similarity_result = await asyncio.to_thread(
            check_similarity,
            script_text=script_text.strip(),
            podcast_type=podcast_type,
            similarity_threshold=0.8
        )

        if similarity_result["has_similar"]:
            similar_count = similarity_result["similar_count"]
            most_similar = similarity_result["most_similar"]

            similarity_data = {
                "has_similar": True,
                "similar_count": similar_count,
                "most_similar": {
                    "topic": most_similar["metadata"].get("topic", "未知"),
                    "similarity": most_similar["similarity"],
                    "text_preview": most_similar["text"][:200] + "..." if len(most_similar["text"]) > 200 else most_similar["text"]
                },
                "similar_scripts": [
                    {
                        "topic": s["metadata"].get("topic", "未知"),
                        "similarity": s["similarity"],
                        "timestamp": s["metadata"].get("timestamp", "")
                    }
                    for s in similarity_result["similar_scripts"]
                ]
            }
            yield self._create_event("similarity_warning", similarity_data)

            pending_path = script_path.replace(".txt", "_pending.txt")
            with open(pending_path, "w", encoding="utf-8") as f:
                f.write(script_text.strip())
            script_abs_path = os.path.abspath(pending_path)

            confirm_data = {
                "script_path": script_abs_path,
                "script_text": script_text.strip(),
                "topic": topic,
                "podcast_type": podcast_type,
                "language": language,
                "similar_scripts": similarity_result["similar_scripts"]
            }
            yield self._create_event("awaiting_confirmation", confirm_data)

            yield self._create_event("result", {
                "audio": None,
                "script": script_abs_path,
                "needs_confirmation": True
            })
        else:
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(script_text.strip())
            script_abs_path = os.path.abspath(script_path)

            await asyncio.to_thread(
                store_script_to_vector_db,
                script_text=script_text.strip(),
                podcast_type=podcast_type,
                topic=topic,
                script_path=script_abs_path
            )

            try:
                script_manager.save_script(
                    script_type=podcast_type,
                    topic=topic or f"{podcast_type}播客",
                    script_content=script_text.strip(),
                    script_path=script_abs_path,
                    language=language
                )
            except Exception as e:
                print(f"⚠️ 保存脚本到数据库失败: {e}")

            yield self._create_event("result", {"audio": None, "script": script_abs_path})

    async def _handle_synthesize_audio(self, args: Dict[str, Any], session_id: str):
        try:
            from backend.services.tts_service import text_to_final_audio
            
            podcast_type = args.get("type")
            voice_name_arg = args.get("voice_name")
            script_text = args.get("script_text")
            
            yield self._create_status_event("正在合成语音...", session_id)
            
            tts_cfg = settings_manager.get_tts_config()
            voice_name = voice_name_arg or select_voice_name(podcast_type, tts_cfg)
            
            if not script_text:
                raise ValueError("未找到可合成的播客文本")
            
            final_audio = await asyncio.to_thread(text_to_final_audio, script_text.strip(), voice_name)
            
            tool_result_text = f"已合成音频：{os.path.basename(final_audio)}"
            yield self._create_event("result", {
                "audio": final_audio, 
                "script": None,
                "text": tool_result_text
            })
            
        except asyncio.TimeoutError:
            yield self._create_status_event("语音合成超时", session_id)
        except Exception as e:
            yield self._create_status_event(f"语音合成失败: {str(e)}", session_id)

# 全局实例
tool_service = ToolService()

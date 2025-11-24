#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
播客制作系统 FastAPI 后端
提供聊天、播客生成和管理功能的API接口
"""

import os
import sys
import time
import uuid
import json
import asyncio
from datetime import datetime
from typing import Optional, List, Dict, Any
from pathlib import Path

from fastapi import FastAPI, HTTPException, BackgroundTasks, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse, StreamingResponse
import hashlib
from pydantic import BaseModel, Field
import uvicorn
import mysql.connector
from mysql.connector import Error

# 添加项目根目录到系统路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 导入项目模块
from backend.apps.chat import process_user_input, chat_memory, tools
from backend.apps.pipeline import PodcastPipeline
from backend.core.hot_topic import get_hot_topic
from backend.integrations.upload import upload_episode_to_buzzsprout

# 导入模型管理器
from backend.db.model_manager import model_manager
# 导入聊天记录管理器
from backend.db.chat_history_manager import ChatHistoryManager
# 导入模型使用跟踪器
from backend.db.model_usage_tracker import ModelUsageTracker

# 从.env文件加载环境变量
from dotenv import load_dotenv
from backend.core.settings_manager import settings_manager
load_dotenv()

# 获取模型名称
MODEL_NAME = os.getenv("MODEL_NAME", "gemini-2.5-flash")

def _env_bool(key: str, default: bool = True) -> bool:
    raw = os.getenv(key)
    if raw is None:
        return default
    return raw.strip().lower() not in {"0", "false", "no", "off"}

ENABLE_TTS = _env_bool("ENABLE_TTS", True)
_tts_env_key = os.getenv("DASHSCOPE_API_KEY", "").strip()
_tts_cfg_key = ""
try:
    _tts_cfg_key = settings_manager.get_ai_settings().get("api_key", "").strip()
except Exception:
    _tts_cfg_key = ""
HAS_TTS_CREDENTIALS = bool(_tts_env_key or _tts_cfg_key)
try:
    TTS_TIMEOUT_SECONDS = max(15, int(os.getenv("TTS_TIMEOUT_SECONDS", "90")))
except ValueError:
    TTS_TIMEOUT_SECONDS = 90

# 创建FastAPI应用
app = FastAPI(
    title="播客制作系统API",
    description="提供播客生成、聊天交互和管理功能的API服务",
    version="1.0.0"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境中应该设置为具体的前端域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Access-Control-Allow-Origin", "Access-Control-Allow-Credentials"]
)

# 数据模型定义
class ChatRequest(BaseModel):
    message: str = Field(..., description="用户输入的消息")
    type: str = Field(default="general", description="聊天类型: general, science, bedtime, jokes")
    session_id: Optional[str] = Field(None, description="会话ID，用于维护对话上下文")

class ChatResponse(BaseModel):
    response: str = Field(..., description="AI助手的回复")
    timestamp: str = Field(..., description="回复时间戳")
    session_id: str = Field(..., description="会话ID")

class PodcastGenerateRequest(BaseModel):
    topic: str = Field(..., description="播客主题")
    type: str = Field(..., description="播客类型: news, jokes, bedtime, science")
    language: str = Field(default="chinese", description="语言: chinese, english")
    audience_age: Optional[int] = Field(None, description="目标受众年龄（仅睡前故事需要）")
    description: Optional[str] = Field(None, description="详细描述")

class PodcastInfo(BaseModel):
    id: str = Field(..., description="播客ID")
    title: str = Field(..., description="播客标题")
    type: str = Field(..., description="播客类型")
    status: str = Field(..., description="状态: 处理中, 已完成, 失败")
    duration: Optional[str] = Field(None, description="时长")
    created_at: str = Field(..., description="创建时间")
    audio_file: Optional[str] = Field(None, description="音频文件路径")
    script_file: Optional[str] = Field(None, description="脚本文件路径")

class AudioFileInfo(BaseModel):
    id: str = Field(..., description="文件ID")
    filename: str = Field(..., description="文件名")
    size: str = Field(..., description="文件大小")
    duration: str = Field(..., description="音频时长")
    created_at: str = Field(..., description="创建时间")
    podcast_id: str = Field(..., description="关联的播客ID")
    podcast_title: str = Field(..., description="关联的播客标题")

# 内存存储（生产环境中应该使用数据库）
podcasts_db = {}
audio_files_db = {}
chat_sessions = {}
generation_tasks = {}

# 初始化聊天记录管理器
chat_history_manager = ChatHistoryManager()
# 初始化模型使用跟踪器
usage_tracker = ModelUsageTracker()

# API路由
@app.get("/")
async def root():
    """根路径，返回API信息"""
    return {
        "message": "播客制作系统API",
        "version": "1.0.0",
        "docs": "/docs",
        "model": MODEL_NAME
    }

@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/api/test/db")
async def test_database():
    """测试数据库连接和保存功能"""
    try:
        # 测试聊天记录保存
        test_messages = [
            {"type": "user", "content": "测试消息", "timestamp": datetime.now().strftime("%H:%M:%S")},
            {"type": "ai", "content": "测试回复", "timestamp": datetime.now().strftime("%H:%M:%S")}
        ]
        test_chat_id = chat_history_manager.create_or_update_chat(
            user_id="test",
            title="数据库测试",
            messages=test_messages,
            chat_id=None
        )
        
        # 测试模型使用记录
        usage_tracker.log_model_usage(
            model_name="test-model",
            start_time=datetime.now(),
            end_time=datetime.now(),
            usage_metadata={"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
            user_input="测试输入",
            model_response="测试输出",
            function_call=""
        )
        
        return {
            "success": True,
            "message": "数据库测试成功",
            "test_chat_id": test_chat_id,
            "chat_history_db": chat_history_manager.db_config['database'],
            "model_usage_db": usage_tracker.db_config['database']
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e),
            "chat_history_db": chat_history_manager.db_config['database'],
            "model_usage_db": usage_tracker.db_config['database']
        }

@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """聊天接口，处理用户消息并返回AI回复"""
    try:
        # 获取或创建会话ID
        session_id = request.session_id or str(uuid.uuid4())
        
        # 记录开始时间
        start_time = datetime.now()
        
        # 处理用户输入
        response = process_user_input(request.message)
        
        # 记录结束时间
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # 检查响应是否包含音频信息
        if isinstance(response, dict) and "audio" in response and "script" in response:
            # 如果是音频生成结果，返回包含音频信息的响应
            response_text = f"已成功生成播客音频: {response.get('title', '未命名播客')}"
        else:
            # 普通文本响应
            response_text = response
        
        # 返回响应
        return ChatResponse(
            response=response_text,
            timestamp=end_time.isoformat(),
            session_id=session_id
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"处理聊天请求失败: {str(e)}")

@app.get("/api/chat/stream")
async def chat_stream(message: str, type: str = "general", session_id: Optional[str] = None, chat_id: Optional[int] = None):
    try:
        print("=" * 80)
        print(f"📨 [API] 收到流式聊天请求")
        print(f"📨 [API] message={message[:50]}...")
        print(f"📨 [API] type={type}, chat_id={chat_id}")
        print("=" * 80)
        sid = session_id or str(uuid.uuid4())
        
        # 记录开始时间
        start_time = datetime.now()
        
        # 获取或创建聊天记录
        current_chat_id = chat_id
        user_id = "default"
        
        # 如果存在chat_id，加载历史消息
        messages_list = []
        if current_chat_id:
            try:
                print(f"📖 [API] 加载历史消息，chat_id={current_chat_id}")
                chat_detail = chat_history_manager.get_chat_detail(current_chat_id)
                if chat_detail:
                    messages_list = chat_detail["messages"]
                    print(f"📖 [API] 加载到 {len(messages_list)} 条历史消息")
                    # 恢复chat_memory
                    chat_memory.clear_history()
                    for msg in messages_list:
                        role = "user" if msg.get("type") == "user" else "assistant"
                        chat_memory.add_message(role, msg.get("content", ""))
            except Exception as e:
                print(f"❌ [API] 加载历史消息失败: {e}")
                import traceback
                traceback.print_exc()
                messages_list = []
        
        # 添加用户消息
        user_msg = {
            "type": "user",
            "content": message,
            "timestamp": datetime.now().strftime("%H:%M:%S")
        }
        messages_list.append(user_msg)
        chat_memory.add_message("user", message)
        contents = chat_memory.get_conversation_history()
        # 从设置管理器获取最新的模型名称，确保设置更改后立即生效
        ai_settings = settings_manager.get_ai_settings()
        current_model_name = ai_settings.get("model") or MODEL_NAME
        model = model_manager.get_model(current_model_name)
        print(f"🤖 [API] 已获取模型: {current_model_name}")
        print(f"📝 [API] 当前消息列表长度: {len(messages_list)}")
        
        # 使用列表来存储current_chat_id，以便在闭包中修改
        chat_id_ref = [current_chat_id]
        
        # 立即发送一个初始响应，确保连接建立
        async def event_iter():
            # 发送初始连接确认事件
            yield "data: " + json.dumps({"type": "status", "text": "连接已建立，正在处理您的请求..."}) + "\n\n"
            
            full = ""
            print("=" * 80)
            print("🚀 [CHAT_STREAM] 开始流式响应")
            print(f"🚀 [CHAT_STREAM] 消息: {message[:50]}...")
            print(f"🚀 [CHAT_STREAM] chat_id: {chat_id_ref[0]}")
            print(f"🚀 [CHAT_STREAM] messages_list长度: {len(messages_list)}")
            print("=" * 80)
            tool_name = None
            tool_args_buf = ""
            sent_start_status = False
            chosen_type = type
            similarity_result = {"has_similar": False}  
            try:
                m = message.lower()
                if ("笑话" in message) or ("joke" in m):
                    chosen_type = "jokes"
                elif ("睡前" in message) or ("bedtime" in m):
                    chosen_type = "bedtime"
                elif ("科普" in message) or ("science" in m):
                    chosen_type = "science"
            except Exception:
                pass
            
            print(f"选择的类型: {chosen_type}")
            
            # 用于存储usage_metadata和response对象
            usage_metadata_ref = [{}]
            response_obj = None
            
            try:
                print("开始流式生成内容")
                stream_result = model.stream_generate_with_tools(contents, tools)
                print(f"模型流生成器: {stream_result}")
                
                stream_ended = False
                tool_call_occurred = False  # 标记是否发生了工具调用
                tool_result_text = ""  # 存储工具执行的结果文本
                tool_audio = None
                tool_script = None
                
                # 第一轮：处理初始流
                for ev in stream_result:
                    if not ev:
                        continue
                    print(f"收到事件: {ev}")
                    if isinstance(ev, dict):
                        # 检查是否有usage_metadata
                        if ev.get("type") == "usage" or "usage_metadata" in ev:
                            usage_metadata_ref[0] = ev.get("usage_metadata", ev.get("usage", {}))
                        elif ev.get("type") == "finish" and ev.get("reason") == "tool_calls":
                            # 工具调用，需要执行工具，然后继续生成
                            tool_call_occurred = True
                            print(f"🔧 [CHAT_STREAM] 收到工具调用finish事件，准备执行工具")
                            # 跳出循环，执行工具调用
                            break
                        elif ev.get("type") == "finish":
                            # 流式生成正常结束（非工具调用）
                            stream_ended = True
                            print(f"✅ [CHAT_STREAM] 收到finish事件: {ev.get('reason', 'unknown')}")
                            # 继续处理，不break，让后续保存代码执行
                        elif ev.get("type") == "token" and ev.get("text"):
                            text = ev.get("text")
                            full += text
                            # 确保每次发送完整的事件
                            event_data = json.dumps({"type": "token", "text": text, "session_id": sid})
                            print(f"发送token事件: {event_data}")
                            yield f"data: {event_data}\n\n"
                        elif ev.get("type") == "tool_delta":
                            if not sent_start_status:
                                sent_start_status = True
                                status_msg = "正在处理您的请求..."
                                event_data = json.dumps({"type": "status", "text": status_msg, "session_id": sid})
                                print(f"发送status事件: {event_data}")
                                yield f"data: {event_data}\n\n"
                            if ev.get("name"):
                                tool_name = ev.get("name")
                            if ev.get("arguments"):
                                tool_args_buf += ev.get("arguments")
                    elif isinstance(ev, str):
                        full += ev
                        # 确保每次发送完整的事件
                        event_data = json.dumps({"type": "token", "text": ev, "session_id": sid})
                        print(f"发送token事件: {event_data}")
                        yield f"data: {event_data}\n\n"
                
                # 如果发生了工具调用，执行工具并继续生成
                if tool_call_occurred:
                    func = tool_name or "generate_podcast"
                    func_args = {}
                    if tool_args_buf:
                        try:
                            func_args = json.loads(tool_args_buf)
                        except Exception:
                            func_args = {}
                    if "topic" not in func_args:
                        func_args["topic"] = message
                    if "type" not in func_args and chosen_type:
                        func_args["type"] = chosen_type if chosen_type in ["news","jokes","bedtime","science"] else "science"
                    if "language" not in func_args:
                        func_args["language"] = "chinese"
                    event_data = json.dumps({"type": "status", "text": "正在生成播客脚本..."})
                    print(f"发送status事件: {event_data}")
                    yield f"data: {event_data}\n\n"
                    audio = None
                    script = None
                    try:
                        if func_args.get("type") == "news":
                            from backend.apps.pipeline import PodcastPipeline
                            pipeline = PodcastPipeline()
                            result = pipeline.broadcast_pipeline(
                                specific_topic=func_args.get("topic"),
                                language=func_args.get("language", "chinese")
                            )
                            audio = result.get("final_audio")
                            script = result.get("broadcast_file")
                        else:
                            from backend.agents.base import get_agent_and_voice
                            from backend.tts.voice import script_to_final_audio
                            chosen = func_args.get("type")
                            topic = func_args.get("topic")
                            language = func_args.get("language","chinese")
                            print(f"创建{chosen}代理，主题: {topic}, 语言: {language}")
                            # 从设置管理器获取最新的模型名称
                            ai_settings = settings_manager.get_ai_settings()
                            current_model_name = ai_settings.get("model") or MODEL_NAME
                            agent, voice_name, filename_prefix = get_agent_and_voice(chosen, current_model_name)
                            if chosen == "bedtime":
                                gen = agent.run_streaming(topic, language, func_args.get("audience_age"))
                            else:
                                gen = agent.run_streaming(topic, language)
                            script_text = ""
                            print(f"开始流式生成{chosen}内容")
                            for tok in gen:
                                if tok:
                                    print(f"脚本流式token: {str(tok)[:100]}")
                                    script_text += tok
                                    full += tok  # 将工具生成的内容也累积到full中
                                    # 确保每次发送完整的事件
                                    event_data = json.dumps({"type": "token", "text": tok, "session_id": sid})
                                    print(f"发送token事件: {event_data}")
                                    yield f"data: {event_data}\n\n"
                            print(f"{chosen}内容生成完成，长度: {len(script_text)}")
                            
                            # 初始化音频生成标志（在检测相似度之前）
                            audio_generation_enabled = ENABLE_TTS and HAS_TTS_CREDENTIALS
                            
                            # 检测相似度
                            event_data = json.dumps({"type": "status", "text": "正在检测内容相似度..."})
                            print(f"发送status事件: {event_data}")
                            yield f"data: {event_data}\n\n"
                            
                            from backend.agents.similarity_checker import check_similarity, store_script_to_vector_db
                            similarity_result = check_similarity(
                                script_text=script_text.strip(),
                                podcast_type=filename_prefix,
                                similarity_threshold=0.8
                            )
                            
                            # 如果存在相似内容，发送相似度警告事件
                            if similarity_result["has_similar"]:
                                most_similar = similarity_result["most_similar"]
                                similar_count = similarity_result["similar_count"]
                                
                                similarity_data = {
                                    "type": "similarity_warning",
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
                                event_data = json.dumps(similarity_data)
                                print(f"发送similarity_warning事件: 找到{similar_count}个相似内容")
                                yield f"data: {event_data}\n\n"
                                
                                # 等待用户决定是否重新生成
                                # 这里我们发送一个需要用户响应的事件
                                # 由于是流式响应，我们需要暂存当前状态
                                # 用户可以通过新的API端点来决定是否重新生成
                                
                                # 暂时保存脚本（标记为待确认）
                                ts = time.strftime("%Y%m%d_%H%M%S")
                                out_dir = os.path.join("data", "output", "text")
                                os.makedirs(out_dir, exist_ok=True)
                                script_path = os.path.join(out_dir, f"{ts}_{filename_prefix}_broadcast_script_pending.txt")
                                with open(script_path, "w", encoding="utf-8") as f:
                                    f.write(script_text.strip())
                                script_abs_path = os.path.abspath(script_path)
                                
                                # 发送等待确认事件，包含脚本路径
                                confirm_data = {
                                    "type": "awaiting_confirmation",
                                    "script_path": script_abs_path,
                                    "script_text": script_text.strip(),
                                    "topic": topic,
                                    "podcast_type": filename_prefix,
                                    "language": language,
                                    "similar_scripts": similarity_result["similar_scripts"]
                                }
                                event_data = json.dumps(confirm_data)
                                print(f"发送awaiting_confirmation事件")
                                yield f"data: {event_data}\n\n"
                                
                                # 不继续生成音频，等待用户确认
                                # 退出工具调用处理
                                audio = None
                                script = script_abs_path
                                event_data = json.dumps({"type": "result", "audio": None, "script": script, "needs_confirmation": True})
                                print(f"发送result事件（需要确认）: {event_data}")
                                yield f"data: {event_data}\n\n"
                            else:
                                # 没有相似内容，继续正常流程
                                print(f"未发现相似内容，继续生成流程")
                                
                                # 保存脚本
                                ts = time.strftime("%Y%m%d_%H%M%S")
                                out_dir = os.path.join("data", "output", "text")
                                os.makedirs(out_dir, exist_ok=True)
                                script_path = os.path.join(out_dir, f"{ts}_{filename_prefix}_broadcast_script.txt")
                                with open(script_path, "w", encoding="utf-8") as f:
                                    f.write(script_text.strip())
                                script_abs_path = os.path.abspath(script_path)
                                
                                # 存储到向量数据库
                                store_script_to_vector_db(
                                    script_text=script_text.strip(),
                                    podcast_type=filename_prefix,
                                    topic=topic,
                                    script_path=script_abs_path
                                )
                                
                                audio = None
                                script = script_abs_path
                            
                            # 只有在没有相似内容时才生成音频
                            if audio_generation_enabled and not similarity_result["has_similar"]:
                                event_data = json.dumps({"type": "status", "text": "正在合成语音..."})
                                print(f"发送status事件: {event_data}")
                                yield f"data: {event_data}\n\n"
                                try:
                                    final_audio, abs_script = await asyncio.wait_for(
                                        asyncio.to_thread(script_to_final_audio, script_abs_path, voice_name=voice_name),
                                        timeout=TTS_TIMEOUT_SECONDS
                                    )
                                    audio = final_audio
                                    script = abs_script
                                except asyncio.TimeoutError:
                                    warning_msg = "语音合成超时，已提供文本脚本"
                                    print(f"⚠️ [CHAT_STREAM] {warning_msg}")
                                    event_data = json.dumps({"type": "status", "text": warning_msg})
                                    yield f"data: {event_data}\n\n"
                                except Exception as audio_err:
                                    warning_msg = f"语音合成失败，将仅返回脚本文本: {audio_err}"
                                    print(f"❌ [CHAT_STREAM] {warning_msg}")
                                    event_data = json.dumps({"type": "status", "text": "语音合成失败，已提供脚本"})
                                    yield f"data: {event_data}\n\n"
                            elif not similarity_result["has_similar"]:
                                reason = "未启用语音合成" if not ENABLE_TTS else "缺少语音合成凭证"
                                print(f"ℹ️ [CHAT_STREAM] {reason}，仅返回脚本内容。")
                                
                            # 只有在没有相似内容时才发送最终result事件
                            if not similarity_result["has_similar"]:
                                event_data = json.dumps({"type": "result", "audio": audio, "script": script})
                                print(f"发送result事件: {event_data}")
                                yield f"data: {event_data}\n\n"
                    except Exception as e:
                        event_data = json.dumps({"type": "error", "error": str(e)})
                        print(f"发送error事件: {event_data}")
                        yield f"data: {event_data}\n\n"
                    
                    # 工具调用完成，将工具结果添加到对话历史
                    # 检查是否需要等待用户确认（存在相似内容）
                    needs_confirmation = similarity_result.get("has_similar", False)
                    
                    if needs_confirmation:
                        tool_result_text = f"已生成播客脚本，但检测到{similarity_result['similar_count']}个相似内容，正在等待您的确认..."
                    else:
                        tool_result_text = f"已成功生成播客：{func_args.get('topic', '')}"
                        if audio and script:
                            tool_result_text += f"，音频文件：{os.path.basename(audio)}"
                    
                    # 将工具结果添加到chat_memory，以便模型继续生成
                    if full:
                        chat_memory.add_message("assistant", full)
                    else:
                        full = tool_result_text
                        chat_memory.add_message("assistant", tool_result_text)
                    
                    # 发送工具完成信号（不是整个流完成）
                    event_data = json.dumps({"type": "tool_done", "session_id": sid})
                    print(f"发送tool_done事件: {event_data}")
                    yield f"data: {event_data}\n\n"
                    
                    # 如果需要确认，跳过第二轮模型调用
                    if needs_confirmation:
                        print(f"⚠️ [CHAT_STREAM] 检测到相似内容，跳过第二轮模型调用，等待用户确认")
                        stream_ended = True
                    else:
                        # 工具调用后，需要再次调用模型生成最终回复
                        print(f"🔄 [CHAT_STREAM] 工具调用完成，准备调用模型生成最终回复")
                        print(f"🔄 [CHAT_STREAM] 当前full内容: {full[:100]}...")
                    
                    # 再次调用模型，传入工具结果（添加超时保护）
                    # 只有在不需要确认时才执行第二轮调用
                    if not needs_confirmation:
                        try:
                            # 将工具结果作为助手补充信息，避免不支持的tool角色
                            chat_memory.add_message("assistant", tool_result_text)
                            
                            # 获取更新后的对话历史
                            updated_contents = chat_memory.get_conversation_history()
                            
                            # 再次调用模型生成最终回复
                            print(f"🔄 [CHAT_STREAM] 开始第二轮模型调用生成最终回复")
                            second_stream_result = model.stream_generate_with_tools(updated_contents, tools)
                            
                            # 处理第二轮生成的流（添加超时保护）
                            second_full = ""
                            max_iterations = 10000  # 防止无限循环
                            iteration_count = 0
                            last_event_time = datetime.now()
                            
                            for second_ev in second_stream_result:
                                iteration_count += 1
                                if iteration_count > max_iterations:
                                    print(f"⚠️ [CHAT_STREAM] 第二轮生成迭代次数过多，强制结束")
                                    break
                                
                                # 检查超时（30秒无新事件则超时）
                                if (datetime.now() - last_event_time).total_seconds() > 30:
                                    print(f"⚠️ [CHAT_STREAM] 第二轮生成超时，强制结束")
                                    break
                                
                                if not second_ev:
                                    continue
                                
                                last_event_time = datetime.now()
                                print(f"收到第二轮事件: {second_ev}")
                                
                                if isinstance(second_ev, dict):
                                    if second_ev.get("type") == "usage" or "usage_metadata" in second_ev:
                                        # 合并usage_metadata
                                        second_usage = second_ev.get("usage_metadata", second_ev.get("usage", {}))
                                        if usage_metadata_ref[0]:
                                            usage_metadata_ref[0] = {
                                                "prompt_tokens": usage_metadata_ref[0].get("prompt_tokens", 0) + second_usage.get("prompt_tokens", 0),
                                                "completion_tokens": usage_metadata_ref[0].get("completion_tokens", 0) + second_usage.get("completion_tokens", 0),
                                                "total_tokens": usage_metadata_ref[0].get("total_tokens", 0) + second_usage.get("total_tokens", 0)
                                            }
                                        else:
                                            usage_metadata_ref[0] = second_usage
                                    elif second_ev.get("type") == "token" and second_ev.get("text"):
                                        text = second_ev.get("text")
                                        second_full += text
                                        full += text  # 累积到总内容中
                                        event_data = json.dumps({"type": "token", "text": text, "session_id": sid})
                                        yield f"data: {event_data}\n\n"
                                    elif second_ev.get("type") == "finish":
                                        stream_ended = True
                                        print(f"✅ [CHAT_STREAM] 第二轮生成完成: {second_ev.get('reason', 'unknown')}")
                                        break  # 收到finish事件，跳出循环
                                    elif second_ev.get("type") == "error":
                                        print(f"❌ [CHAT_STREAM] 第二轮生成出错: {second_ev.get('error', 'unknown')}")
                                        stream_ended = True
                                        break
                                elif isinstance(second_ev, str):
                                    second_full += second_ev
                                    full += second_ev
                                    event_data = json.dumps({"type": "token", "text": second_ev, "session_id": sid})
                                    yield f"data: {event_data}\n\n"
                            
                            print(f"✅ [CHAT_STREAM] 第二轮生成完成，内容长度: {len(second_full)}")
                            # 确保stream_ended被设置
                            if not stream_ended:
                                stream_ended = True
                                print(f"⚠️ [CHAT_STREAM] 第二轮生成完成但未收到finish事件，手动设置stream_ended=True")
                        except Exception as second_error:
                            print(f"❌ [CHAT_STREAM] 第二轮模型调用失败: {second_error}")
                            import traceback
                            traceback.print_exc()
                            # 即使失败，也继续使用工具生成的内容
                            stream_ended = True
                    else:
                        # 如果跳过了第二轮调用（因为需要确认），确保stream_ended被设置
                        stream_ended = True
                        print(f"⚠️ [CHAT_STREAM] 已跳过第二轮模型调用，等待用户确认")
                else:
                    # 没有工具调用，确保stream_ended被设置
                    if not stream_ended:
                        stream_ended = True
                        print(f"⚠️ [CHAT_STREAM] 流已结束但stream_ended未设置，手动设置stream_ended=True")
                
                # 确保stream_ended被设置（无论是否有工具调用）
                if not stream_ended:
                    stream_ended = True
                    print(f"⚠️ [CHAT_STREAM] 流已结束但stream_ended未设置，手动设置stream_ended=True")
                
                # 记录结束时间
                end_time = datetime.now()
                
                print("=" * 80)
                print("📝 [CHAT_STREAM] 流式生成完成")
                print(f"📝 [CHAT_STREAM] full内容长度: {len(full)}")
                print(f"📝 [CHAT_STREAM] messages_list长度: {len(messages_list)}")
                print(f"📝 [CHAT_STREAM] tool_call_occurred: {tool_call_occurred}")
                print(f"📝 [CHAT_STREAM] stream_ended: {stream_ended}")
                print("=" * 80)
                
                # 添加AI回复到消息列表（只有在有内容时才添加）
                if full or tool_call_occurred:
                    ai_msg = {
                        "type": "ai",
                        "content": full if full else "(工具调用完成，但无文本回复)",
                        "timestamp": datetime.now().strftime("%H:%M:%S")
                    }
                    messages_list.append(ai_msg)
                    chat_memory.add_message("assistant", full if full else "(工具调用完成，但无文本回复)")
                
                # 保存或更新聊天记录到数据库（无论是否有内容都保存）
                saved_chat_id = None
                try:
                    # 生成标题（使用第一条用户消息的前30个字符）
                    title = message[:30] if message else "新对话"
                    if len(message) > 30:
                        title += "..."
                    
                    print("=" * 80)
                    print(f"💾 [CHAT_STREAM] 准备保存聊天记录")
                    print(f"💾 [CHAT_STREAM] title={title}")
                    print(f"💾 [CHAT_STREAM] messages_count={len(messages_list)}")
                    print(f"💾 [CHAT_STREAM] chat_id={chat_id_ref[0]}")
                    print("=" * 80)
                    
                    saved_chat_id = chat_history_manager.create_or_update_chat(
                        user_id=user_id,
                        title=title,
                        messages=messages_list,
                        chat_id=chat_id_ref[0]
                    )
                    chat_id_ref[0] = saved_chat_id
                    print(f"✅ [CHAT_STREAM] 成功保存聊天记录到数据库，chat_id: {saved_chat_id}")
                    
                    # 发送chat_id给前端
                    event_data = json.dumps({"type": "chat_id", "chat_id": saved_chat_id, "session_id": sid})
                    yield f"data: {event_data}\n\n"
                except Exception as save_error:
                    print(f"❌ [CHAT_STREAM] 保存聊天记录失败: {save_error}")
                    import traceback
                    traceback.print_exc()
                    # 不中断流程，继续发送done事件
                
                # 记录模型使用情况
                try:
                    # 流式生成时，usage_metadata通常在最后一个chunk中，但我们已经处理完了
                    # 使用usage_metadata_ref中存储的信息，如果没有则使用默认值
                    usage_meta = usage_metadata_ref[0] if usage_metadata_ref[0] else {}
                    
                    print(f"💾 [CHAT_STREAM] 准备记录模型使用情况: model={current_model_name}, duration={(end_time - start_time).total_seconds()}s")
                    usage_tracker.log_model_usage(
                        model_name=current_model_name,
                        start_time=start_time,
                        end_time=end_time,
                        usage_metadata={
                            'prompt_tokens': usage_meta.get('prompt_tokens', 0),
                            'completion_tokens': usage_meta.get('completion_tokens', 0),
                            'total_tokens': usage_meta.get('total_tokens', 0)
                        },
                        user_input=message[:500] if len(message) > 500 else message,  # 限制长度
                        model_response=full[:1000] if len(full) > 1000 else full,  # 限制长度
                        function_call=""
                    )
                    print(f"✅ [CHAT_STREAM] 成功记录模型使用情况到数据库")
                except Exception as usage_error:
                    print(f"❌ [CHAT_STREAM] 记录模型使用情况失败: {usage_error}")
                    import traceback
                    traceback.print_exc()
                    # 不中断流程
                
                event_data = json.dumps({"type": "done", "session_id": sid})
                print(f"📤 [CHAT_STREAM] 发送done事件")
                yield f"data: {event_data}\n\n"
            except Exception as e:
                print(f"❌ [CHAT_STREAM] 流式生成过程中出错: {e}")
                import traceback
                traceback.print_exc()
                
                # 即使出错，也尝试保存已收集的消息
                if messages_list:
                    try:
                        print(f"💾 [CHAT_STREAM] 尝试保存出错前的消息...")
                        title = message[:30] if message else "新对话"
                        if len(message) > 30:
                            title += "..."
                        saved_chat_id = chat_history_manager.create_or_update_chat(
                            user_id=user_id,
                            title=title,
                            messages=messages_list,
                            chat_id=chat_id_ref[0]
                        )
                        print(f"✅ [CHAT_STREAM] 已保存出错前的消息，chat_id: {saved_chat_id}")
                    except Exception as save_err:
                        print(f"❌ [CHAT_STREAM] 保存出错前的消息也失败: {save_err}")
                
                event_data = json.dumps({"type": "error", "error": str(e)})
                print(f"📤 [CHAT_STREAM] 发送error事件")
                yield f"data: {event_data}\n\n"
                
        return StreamingResponse(
            event_iter(), 
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Credentials": "true",
                "Access-Control-Allow-Headers": "Accept, Content-Type",
                "Access-Control-Allow-Methods": "GET, OPTIONS",
                "X-Accel-Buffering": "no",
            }
        )
    except Exception as e:
        print(f"处理流式聊天请求失败: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"处理流式聊天请求失败: {str(e)}")

@app.get("/api/chat/history")
async def get_chat_history(page: int = 1, page_size: int = 20, user_id: str = "default"):
    """获取聊天历史记录列表（分页）"""
    try:
        result = chat_history_manager.get_chat_list(
            user_id=user_id,
            page=page,
            page_size=page_size
        )
        return {
            "history": result["data"],
            "total": result["total"],
            "page": result["page"],
            "page_size": result["page_size"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取聊天历史失败: {str(e)}")

@app.get("/api/chat/history/{session_id}")
async def get_chat_session(session_id: str):
    """获取特定会话的聊天记录"""
    try:
        chat_id = int(session_id)
        chat_detail = chat_history_manager.get_chat_detail(chat_id)
        
        if not chat_detail:
            raise HTTPException(status_code=404, detail="聊天记录不存在")
        
        # 格式化消息，确保包含id字段
        formatted_messages = []
        for idx, msg in enumerate(chat_detail["messages"], 1):
            formatted_messages.append({
                "id": str(idx),
                "type": msg.get("type", "user"),
                "content": msg.get("content", ""),
                "timestamp": msg.get("timestamp", "")
            })
        
        return {
            "messages": formatted_messages,
            "title": chat_detail["title"],
            "created_at": chat_detail["created_at"],
            "updated_at": chat_detail["updated_at"]
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="无效的会话ID")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取会话记录失败: {str(e)}")

@app.post("/api/chat/history/save")
async def save_chat_history(request: Dict[str, Any]):
    """保存聊天记录"""
    try:
        user_id = request.get("user_id", "default")
        title = request.get("title", "新对话")
        messages = request.get("messages", [])
        chat_id = request.get("chat_id")
        
        if not messages:
            raise HTTPException(status_code=400, detail="消息列表不能为空")
        
        result_id = chat_history_manager.create_or_update_chat(
            user_id=user_id,
            title=title,
            messages=messages,
            chat_id=chat_id
        )
        
        return {
            "success": True,
            "chat_id": result_id,
            "message": "聊天记录保存成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存聊天记录失败: {str(e)}")

@app.delete("/api/chat/history/{chat_id}")
async def delete_chat_history(chat_id: int, hard_delete: bool = False):
    """删除聊天记录"""
    try:
        success = chat_history_manager.delete_chat(chat_id, hard_delete=hard_delete)
        
        if not success:
            raise HTTPException(status_code=404, detail="聊天记录不存在")
        
        return {
            "success": True,
            "message": "聊天记录删除成功"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除聊天记录失败: {str(e)}")

@app.delete("/api/chat/history")
async def delete_chat_histories(request: Dict[str, Any]):
    """批量删除聊天记录"""
    try:
        chat_ids = request.get("chat_ids", [])
        hard_delete = request.get("hard_delete", False)
        
        if not chat_ids:
            raise HTTPException(status_code=400, detail="聊天记录ID列表不能为空")
        
        # 转换为整数列表
        try:
            chat_ids_int = [int(cid) for cid in chat_ids]
        except ValueError:
            raise HTTPException(status_code=400, detail="无效的聊天记录ID")
        
        count = chat_history_manager.delete_chats(chat_ids_int, hard_delete=hard_delete)
        
        return {
            "success": True,
            "deleted_count": count,
            "message": f"成功删除 {count} 条聊天记录"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量删除聊天记录失败: {str(e)}")

@app.post("/api/podcasts/generate")
async def generate_podcast(request: PodcastGenerateRequest, background_tasks: BackgroundTasks):
    """生成播客接口，异步处理"""
    try:
        # 创建播客记录
        podcast_id = str(uuid.uuid4())
        created_at = datetime.now().isoformat()
        
        # 初始化播客记录
        podcasts_db[podcast_id] = {
            "id": podcast_id,
            "title": f"{request.type}播客: {request.topic}",
            "type": request.type,
            "status": "处理中",
            "duration": None,
            "created_at": created_at,
            "audio_file": None,
            "script_file": None,
            "topic": request.topic,
            "language": request.language,
            "audience_age": request.audience_age,
            "description": request.description,
            "progress": 0
        }
        
        # 添加后台任务
        background_tasks.add_task(
            process_podcast_generation,
            podcast_id,
            request.topic,
            request.type,
            request.language,
            request.audience_age,
            request.description
        )
        
        return {
            "podcast_id": podcast_id,
            "status": "处理中",
            "message": "播客生成任务已启动，请稍候查看结果"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"启动播客生成任务失败: {str(e)}")

async def process_podcast_generation(podcast_id: str, topic: str, podcast_type: str, 
                                    language: str, audience_age: Optional[int], 
                                    description: Optional[str]):
    """后台处理播客生成任务"""
    try:
        # 更新进度
        podcasts_db[podcast_id]["progress"] = 10
        
        # 根据类型生成播客
        if podcast_type == "news":
            # 使用新闻流水线
            pipeline = PodcastPipeline()
            result = pipeline.broadcast_pipeline(
                specific_topic=topic,
                language=language
            )
            
            # 更新播客记录
            podcasts_db[podcast_id].update({
                "status": "已完成",
                "audio_file": result.get("final_audio"),
                "script_file": result.get("broadcast_file"),
                "progress": 100
            })
            
            # 添加音频文件记录
            if result.get("final_audio"):
                audio_id = str(uuid.uuid4())
                file_size = os.path.getsize(result.get("final_audio")) if os.path.exists(result.get("final_audio")) else 0
                audio_files_db[audio_id] = {
                    "id": audio_id,
                    "filename": os.path.basename(result.get("final_audio")),
                    "size": f"{file_size / (1024*1024):.2f} MB",
                    "duration": "未知",
                    "created_at": datetime.now().isoformat(),
                    "podcast_id": podcast_id,
                    "podcast_title": podcasts_db[podcast_id]["title"],
                    "file_path": result.get("final_audio")
                }
        else:
            from backend.agents.base import get_agent_and_voice
            from backend.tts.voice import script_to_final_audio
            
            # 更新进度
            podcasts_db[podcast_id]["progress"] = 30
            
            # 从设置管理器获取最新的模型名称
            ai_settings = settings_manager.get_ai_settings()
            current_model_name = ai_settings.get("model") or MODEL_NAME
            agent, voice_name, _ = get_agent_and_voice(podcast_type, current_model_name, audience_age)
            if podcast_type == "bedtime":
                script_path = agent.run(topic, language, audience_age)
            else:
                script_path = agent.run(topic, language)
            
            # 更新进度
            podcasts_db[podcast_id]["progress"] = 60
            
            final_audio, script_path = script_to_final_audio(script_path, voice_name=voice_name)
            
            # 更新播客记录
            podcasts_db[podcast_id].update({
                "status": "已完成",
                "audio_file": final_audio,
                "script_file": script_path,
                "progress": 100
            })
            
            # 添加音频文件记录
            audio_id = str(uuid.uuid4())
            file_size = os.path.getsize(final_audio) if os.path.exists(final_audio) else 0
            audio_files_db[audio_id] = {
                "id": audio_id,
                "filename": os.path.basename(final_audio),
                "size": f"{file_size / (1024*1024):.2f} MB",
                "duration": "未知",
                "created_at": datetime.now().isoformat(),
                "podcast_id": podcast_id,
                "podcast_title": podcasts_db[podcast_id]["title"],
                "file_path": final_audio
            }
                
    except Exception as e:
        # 更新错误状态
        podcasts_db[podcast_id]["status"] = "失败"
        podcasts_db[podcast_id]["error"] = str(e)
        print(f"播客生成失败: {e}")

@app.get("/api/podcasts/{podcast_id}/progress")
async def get_podcast_progress(podcast_id: str):
    """获取播客生成进度"""
    if podcast_id not in podcasts_db:
        raise HTTPException(status_code=404, detail="播客不存在")
    
    return {
        "podcast_id": podcast_id,
        "status": podcasts_db[podcast_id]["status"],
        "progress": podcasts_db[podcast_id].get("progress", 0),
        "error": podcasts_db[podcast_id].get("error")
    }

@app.get("/api/podcasts", response_model=List[PodcastInfo])
async def get_podcasts():
    """获取播客列表"""
    try:
        # 转换数据库记录为响应模型
        podcast_list = []
        for podcast_id, podcast_data in podcasts_db.items():
            podcast_list.append(PodcastInfo(**podcast_data))
        
        # 按创建时间倒序排列
        podcast_list.sort(key=lambda x: x.created_at, reverse=True)
        
        return podcast_list
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取播客列表失败: {str(e)}")

@app.get("/api/podcasts/{podcast_id}")
async def get_podcast(podcast_id: str):
    """获取特定播客详情"""
    if podcast_id not in podcasts_db:
        raise HTTPException(status_code=404, detail="播客不存在")
    
    return podcasts_db[podcast_id]

@app.get("/api/podcasts/{podcast_id}/content")
async def get_podcast_content(podcast_id: str):
    """获取播客内容（脚本）"""
    if podcast_id not in podcasts_db:
        raise HTTPException(status_code=404, detail="播客不存在")
    
    script_file = podcasts_db[podcast_id].get("script_file")
    if not script_file or not os.path.exists(script_file):
        raise HTTPException(status_code=404, detail="播客脚本文件不存在")
    
    try:
        with open(script_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return {
            "podcast_id": podcast_id,
            "title": podcasts_db[podcast_id]["title"],
            "content": content
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"读取播客内容失败: {str(e)}")

@app.get("/api/podcasts/{podcast_id}/audio")
async def get_podcast_audio(podcast_id: str):
    """获取播客音频文件"""
    if podcast_id not in podcasts_db:
        raise HTTPException(status_code=404, detail="播客不存在")
    
    audio_file = podcasts_db[podcast_id].get("audio_file")
    if not audio_file or not os.path.exists(audio_file):
        raise HTTPException(status_code=404, detail="播客音频文件不存在")
    
    if audio_file.endswith('.wav'):
        media_type = 'audio/wav'
    elif audio_file.endswith('.pcm'):
        media_type = 'audio/pcm'
    else:
        media_type = 'audio/mpeg'
    return FileResponse(
        path=audio_file,
        filename=os.path.basename(audio_file),
        media_type=media_type
    )

@app.delete("/api/podcasts/{podcast_id}")
async def delete_podcast(podcast_id: str):
    """删除播客"""
    if podcast_id not in podcasts_db:
        raise HTTPException(status_code=404, detail="播客不存在")
    
    try:
        # 删除关联的音频文件记录
        audio_ids_to_delete = []
        for audio_id, audio_data in audio_files_db.items():
            if audio_data["podcast_id"] == podcast_id:
                audio_ids_to_delete.append(audio_id)
        
        for audio_id in audio_ids_to_delete:
            del audio_files_db[audio_id]
        
        # 删除播客记录
        del podcasts_db[podcast_id]
        
        return {"message": "播客删除成功"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除播客失败: {str(e)}")

def ensure_scanned_audio_files():
    try:
        output_dir = os.path.join("data", "output", "audio")
        if not os.path.exists(output_dir):
            return
        for fname in os.listdir(output_dir):
            if not (fname.lower().endswith('.wav') or fname.lower().endswith('.pcm')):
                continue
            fpath = os.path.join(output_dir, fname)
            if not os.path.isfile(fpath):
                continue
            fid = hashlib.md5(fpath.encode('utf-8')).hexdigest()
            if fid in audio_files_db:
                continue
            size_bytes = os.path.getsize(fpath)
            created_at = datetime.fromtimestamp(os.path.getmtime(fpath)).isoformat()
            podcast_id = ''
            podcast_title = ''
            for pid, pdata in podcasts_db.items():
                if pdata.get('audio_file') == fpath:
                    podcast_id = pid
                    podcast_title = pdata.get('title', '')
                    break
            audio_files_db[fid] = {
                'id': fid,
                'filename': fname,
                'size': f"{size_bytes / (1024*1024):.2f} MB",
                'duration': '未知',
                'created_at': created_at,
                'podcast_id': podcast_id,
                'podcast_title': podcast_title,
                'file_path': fpath
            }
    except Exception as e:
        print(f"扫描音频文件失败: {e}")

@app.get("/api/audio-files", response_model=List[AudioFileInfo])
async def get_audio_files():
    """获取音频文件列表（包含已扫描的目录）"""
    try:
        ensure_scanned_audio_files()
        audio_file_list = []
        for audio_id, audio_data in audio_files_db.items():
            audio_file_list.append(AudioFileInfo(**audio_data))
        audio_file_list.sort(key=lambda x: x.created_at, reverse=True)
        return audio_file_list
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取音频文件列表失败: {str(e)}")

@app.get("/api/audio-files/{audio_id}")
async def get_audio_file(audio_id: str):
    """下载音频文件"""
    if audio_id not in audio_files_db:
        raise HTTPException(status_code=404, detail="音频文件不存在")
    
    file_path = audio_files_db[audio_id].get("file_path")
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="音频文件不存在")
    
    if file_path.endswith('.wav'):
        media_type = 'audio/wav'
    elif file_path.endswith('.pcm'):
        media_type = 'audio/pcm'
    else:
        media_type = 'audio/mpeg'
    return FileResponse(
        path=file_path,
        filename=audio_files_db[audio_id]["filename"],
        media_type=media_type
    )

@app.delete("/api/audio-files/{audio_id}")
async def delete_audio_file(audio_id: str):
    """删除音频文件记录并尝试删除物理文件"""
    if audio_id not in audio_files_db:
        raise HTTPException(status_code=404, detail="音频文件不存在")
    try:
        file_path = audio_files_db[audio_id].get("file_path")
        try:
            if file_path and os.path.exists(file_path):
                os.remove(file_path)
        except Exception:
            pass
        del audio_files_db[audio_id]
        return {"message": "音频文件已删除"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除音频文件失败: {str(e)}")

@app.post("/api/podcasts/{podcast_id}/upload")
async def upload_podcast(podcast_id: str, title: str = Form(...)):
    """上传播客到平台"""
    if podcast_id not in podcasts_db:
        raise HTTPException(status_code=404, detail="播客不存在")
    
    try:
        result = upload_episode_to_buzzsprout(title)
        
        # 更新播客状态
        podcasts_db[podcast_id]["uploaded"] = True
        podcasts_db[podcast_id]["upload_result"] = result
        
        return {
            "message": "播客上传成功",
            "result": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"上传播客失败: {str(e)}")

@app.get("/api/hot-topics")
async def get_hot_topics(num: int = 10):
    """获取热点话题"""
    try:
        topics = get_hot_topic(num)
        return {
            "topics": topics,
            "count": len(topics)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取热点话题失败: {str(e)}")

@app.get("/api/stream-audio")
async def stream_audio(path: str):
    """流式传输音频文件"""
    if not path or not os.path.exists(path):
        raise HTTPException(status_code=404, detail="音频文件不存在")
    
    # 确定MIME类型
    if path.endswith('.mp3'):
        media_type = 'audio/mpeg'
    elif path.endswith('.wav'):
        media_type = 'audio/wav'
    elif path.endswith('.pcm'):
        media_type = 'audio/pcm'
    else:
        media_type = 'application/octet-stream'
    
    return FileResponse(
        path=path,
        media_type=media_type,
        headers={
            "Accept-Ranges": "bytes"
        }
    )

@app.get("/api/download-audio")
async def download_audio(path: str):
    """下载音频文件"""
    if not path or not os.path.exists(path):
        raise HTTPException(status_code=404, detail="音频文件不存在")
    
    # 获取文件名
    filename = os.path.basename(path)
    
    # 确定MIME类型
    if path.endswith('.mp3'):
        media_type = 'audio/mpeg'
    elif path.endswith('.wav'):
        media_type = 'audio/wav'
    elif path.endswith('.pcm'):
        media_type = 'audio/pcm'
    else:
        media_type = 'application/octet-stream'
    
    return FileResponse(
        path=path,
        filename=filename,
        media_type=media_type
    )

@app.get("/api/view-script")
async def view_script(path: str):
    """查看脚本内容"""
    if not path or not os.path.exists(path):
        raise HTTPException(status_code=404, detail="脚本文件不存在")
    
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 返回HTML格式的脚本内容
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>播客脚本</title>
            <meta charset="utf-8">
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; margin: 20px; }}
                h1 {{ color: #333; }}
                pre {{ background-color: #f5f5f5; padding: 15px; border-radius: 5px; overflow-x: auto; }}
            </style>
        </head>
        <body>
            <h1>播客脚本</h1>
            <pre>{content}</pre>
        </body>
        </html>
        """
        
        return HTMLResponse(content=html_content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"读取脚本文件失败: {str(e)}")

# 添加一个OPTIONS路由来处理预检请求
@app.options("/api/chat/stream")
async def chat_stream_options():
    return JSONResponse(
        content={"message": "OK"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, OPTIONS",
            "Access-Control-Allow-Headers": "Accept, Content-Type",
            "Access-Control-Allow-Credentials": "true",
        }
    )

class DBConfig(BaseModel):
    host: str | None = None
    port: int | None = None
    user: str | None = None
    password: str | None = None
    database: str | None = None

def _get_db_config(cfg: DBConfig | None = None):
    return {
        "host": (cfg.host if cfg and cfg.host else os.getenv("DB_HOST", "localhost")),
        "port": int(cfg.port if cfg and cfg.port else os.getenv("DB_PORT", 3306)),
        "user": (cfg.user if cfg and cfg.user else os.getenv("DB_USER", "root")),
        "password": (cfg.password if cfg and cfg.password else os.getenv("DB_PASSWORD", "")),
        "database": (cfg.database if cfg and cfg.database else os.getenv("DB_NAME", "")),
    }

def _env_path():
    return os.path.join(project_root, ".env")

def _write_env_vars(new_vars: Dict[str, Any]):
    try:
        env_file = _env_path()
        existing = {}
        if os.path.exists(env_file):
            with open(env_file, "r", encoding="utf-8") as f:
                for line in f.readlines():
                    s = line.strip()
                    if not s or s.startswith("#") or "=" not in s:
                        continue
                    k, v = s.split("=", 1)
                    existing[k.strip()] = v.strip()
        for k, v in new_vars.items():
            if v is None:
                continue
            if isinstance(v, str):
                if (not v.startswith("\"") and not v.startswith("'")):
                    v_out = f"'{v}'"
                else:
                    v_out = v
            else:
                v_out = str(v)
            existing[k] = v_out
            os.environ[k] = str(v)
        lines = []
        # Preserve comments by rewriting from existing map; comments are not preserved
        for k, v in existing.items():
            lines.append(f"{k}={v}\n")
        with open(env_file, "w", encoding="utf-8") as f:
            f.writelines(lines)
        try:
            load_dotenv(dotenv_path=env_file, override=True)
        except Exception:
            pass
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新环境变量失败: {e}")

@app.post("/api/database/connect")
async def database_connect(cfg: DBConfig | None = None):
    try:
        config = _get_db_config(cfg)
        conn = mysql.connector.connect(**config)
        cur = conn.cursor()
        cur.execute("SHOW TABLES")
        tables = [r[0] for r in cur.fetchall()]
        cur.close()
        conn.close()
        sanitized = {**config, "password": None}
        return {"connected": True, "tables": tables, "config": sanitized}
    except Error as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/database/tables")
async def list_tables():
    try:
        config = _get_db_config()
        conn = mysql.connector.connect(**config)
        cur = conn.cursor()
        cur.execute("SHOW TABLES")
        tables = [r[0] for r in cur.fetchall()]
        cur.close()
        conn.close()
        return {"tables": tables}
    except Error as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/database/tables/{table_name}")
async def get_table_data(table_name: str, limit: int = 100):
    try:
        config = _get_db_config()
        conn = mysql.connector.connect(**config)
        cur = conn.cursor()
        cur.execute(f"DESCRIBE `{table_name}`")
        schema_rows = cur.fetchall()
        schema = [
            {
                "Field": r[0],
                "Type": r[1],
                "Null": r[2],
                "Key": r[3],
                "Default": r[4],
                "Extra": r[5],
            }
            for r in schema_rows
        ]
        cur.execute(f"SELECT * FROM `{table_name}` LIMIT %s", (limit,))
        rows = cur.fetchall()
        columns = [d[0] for d in cur.description]
        data = [dict(zip(columns, r)) for r in rows]
        cur.close()
        conn.close()
        return {"schema": schema, "data": data}
    except Error as e:
        raise HTTPException(status_code=400, detail=str(e))

class QueryRequest(BaseModel):
    query: str

@app.post("/api/database/query")
async def execute_query(req: QueryRequest):
    q = (req.query or "").strip()
    if not q:
        raise HTTPException(status_code=400, detail="查询语句不能为空")
    if not q.lower().startswith("select"):
        raise HTTPException(status_code=400, detail="仅允许执行SELECT查询")
    try:
        config = _get_db_config()
        conn = mysql.connector.connect(**config)
        cur = conn.cursor()
        cur.execute(q)
        rows = cur.fetchall()
        columns = [d[0] for d in cur.description]
        data = [dict(zip(columns, r)) for r in rows]
        cur.close()
        conn.close()
        return {"data": data}
    except Error as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/settings")
async def get_settings():
    try:
        from backend.core.settings_manager import settings_manager
        
        db = _get_db_config()
        ai_settings = settings_manager.get_ai_settings()
        audio_settings = settings_manager.get_audio_settings()
        
        # 不返回敏感信息
        ai_settings["api_key"] = ""
        
        return {
            "database": {
                "host": db["host"],
                "port": db["port"],
                "username": db["user"],
                "password": "",
                "database": db["database"],
            },
            "ai": ai_settings,
            "audio": audio_settings
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取设置失败: {e}")

class SaveDatabaseSettings(BaseModel):
    host: str
    port: int
    username: str
    password: str | None = None
    database: str

class SaveAISettings(BaseModel):
    provider: str
    model: str
    api_key: str = ""
    temperature: float = 0.7
    max_tokens: int = 1000
    base_url: str = ""

class SaveAudioSettings(BaseModel):
    tts_model: str = "qwen3-tts-flash"
    male_voice: str = "Ethan"
    female_voice: str = "Cherry"
    default_voice: str = "Cherry"
    speed: float = 1.0
    pitch: int = 0
    volume: float = 1.0
    output_format: str = "mp3"

@app.post("/api/settings/database")
async def save_database_settings(payload: SaveDatabaseSettings):
    try:
        to_write = {
            "DB_HOST": payload.host,
            "DB_PORT": payload.port,
            "DB_USER": payload.username,
            "DB_PASSWORD": payload.password or "",
            "DB_NAME": payload.database,
        }
        _write_env_vars(to_write)
        cfg = _get_db_config(DBConfig(host=payload.host, port=payload.port, user=payload.username, password=payload.password or "", database=payload.database))
        try:
            conn = mysql.connector.connect(**cfg)
            conn.close()
            return {"success": True, "message": "数据库设置已保存并验证连接成功"}
        except Error as e:
            return {"success": True, "message": f"数据库设置已保存，但连接验证失败: {str(e)}"}
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存数据库设置失败: {e}")

@app.post("/api/settings/ai")
async def save_ai_settings(payload: SaveAISettings):
    try:
        from backend.core.settings_manager import settings_manager
        
        ai_settings = {
            "provider": payload.provider,
            "model": payload.model,
            "api_key": payload.api_key,
            "temperature": payload.temperature,
            "max_tokens": payload.max_tokens,
            "base_url": payload.base_url
        }
        
        success = settings_manager.save_ai_settings(ai_settings)
        if success:
            return {"success": True, "message": "AI设置已保存"}
        else:
            raise HTTPException(status_code=500, detail="保存AI设置失败")
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存AI设置失败: {e}")

@app.post("/api/settings/audio")
async def save_audio_settings(payload: SaveAudioSettings):
    try:
        from backend.core.settings_manager import settings_manager
        
        audio_settings = {
            "tts_model": payload.tts_model,
            "male_voice": payload.male_voice,
            "female_voice": payload.female_voice,
            "default_voice": payload.default_voice,
            "speed": payload.speed,
            "pitch": payload.pitch,
            "volume": payload.volume,
            "output_format": payload.output_format
        }
        
        success = settings_manager.save_audio_settings(audio_settings)
        if success:
            return {"success": True, "message": "音频设置已保存"}
        else:
            raise HTTPException(status_code=500, detail="保存音频设置失败")
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存音频设置失败: {e}")

@app.post("/api/settings/test-ai")
async def test_ai_connection():
    try:
        from backend.core.settings_manager import settings_manager
        ai_settings = settings_manager.get_ai_settings()
        
        # 简单验证配置是否完整
        if not ai_settings.get("api_key"):
            return {"success": False, "message": "API密钥未配置"}
        
        if not ai_settings.get("model"):
            return {"success": False, "message": "模型未选择"}
        
        return {"success": True, "message": "AI配置验证通过"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"测试AI连接失败: {e}")

# 相似度检测相关的API端点
class ConfirmGenerationRequest(BaseModel):
    script_path: str = Field(..., description="脚本文件路径")
    regenerate: bool = Field(..., description="是否重新生成")
    topic: str = Field(..., description="播客主题")
    podcast_type: str = Field(..., description="播客类型")
    language: str = Field(default="chinese", description="语言")
    similar_scripts: List[Dict] = Field(default=[], description="相似脚本列表")
    audience_age: Optional[int] = Field(None, description="受众年龄（睡前故事）")

@app.post("/api/podcasts/confirm-generation")
async def confirm_generation(request: ConfirmGenerationRequest):
    """
    确认是否继续生成或重新生成
    
    如果用户选择不重新生成(regenerate=False)，则：
    1. 将待确认的脚本改为正式脚本
    2. 存储到向量数据库
    3. 生成音频
    
    如果用户选择重新生成(regenerate=True)，则：
    1. 使用反重复提示词重新生成脚本
    2. 保存新脚本
    3. 存储到向量数据库
    4. 生成音频
    """
    try:
        if not request.regenerate:
            # 用户选择不重新生成，继续使用现有脚本
            print(f"用户选择使用现有脚本: {request.script_path}")
            
            # 读取脚本内容
            if not os.path.exists(request.script_path):
                raise HTTPException(status_code=404, detail="脚本文件不存在")
            
            with open(request.script_path, 'r', encoding='utf-8') as f:
                script_text = f.read()
            
            # 重命名脚本文件（去掉_pending后缀）
            final_script_path = request.script_path.replace("_pending.txt", ".txt")
            if os.path.exists(request.script_path):
                os.rename(request.script_path, final_script_path)
            
            # 存储到向量数据库
            from backend.agents.similarity_checker import store_script_to_vector_db
            store_script_to_vector_db(
                script_text=script_text,
                podcast_type=request.podcast_type,
                topic=request.topic,
                script_path=final_script_path
            )
            
            # 生成音频
            audio_file = None
            if ENABLE_TTS and HAS_TTS_CREDENTIALS:
                try:
                    from backend.tts.voice import script_to_final_audio
                    from backend.core.settings_manager import settings_manager
                    tts_cfg = settings_manager.get_tts_config()
                    if request.podcast_type == "science":
                        voice_name = tts_cfg.get("male_voice", "Ethan")
                    else:
                        voice_name = tts_cfg.get("default_voice", "Cherry")
                    audio_file, _ = script_to_final_audio(final_script_path, voice_name=voice_name)
                except Exception as e:
                    print(f"生成音频失败: {e}")
            
            return {
                "success": True,
                "regenerated": False,
                "script_path": final_script_path,
                "audio_path": audio_file,
                "message": "已使用原始脚本并生成音频"
            }
        else:
            # 用户选择重新生成
            print(f"用户选择重新生成，将避免{len(request.similar_scripts)}个相似内容")
            
            # 创建反重复提示词
            from backend.agents.similarity_checker import create_anti_repetition_prompt
            from backend.agents.base import get_agent_and_voice
            from backend.tts.voice import script_to_final_audio
            
            # 从设置管理器获取最新的模型名称
            ai_settings = settings_manager.get_ai_settings()
            current_model_name = ai_settings.get("model") or MODEL_NAME
            agent, voice_name, filename_prefix = get_agent_and_voice(
                request.podcast_type, 
                current_model_name, 
                request.audience_age
            )
            
            # 构建原始提示词
            if request.podcast_type == "jokes":
                original_prompt = (
                    f"语言: {request.language}\n"
                    f"任务: 生成一段笑话型播客独白，轻松幽默，时长约1-3分钟。\n"
                    f"主题: {request.topic if request.topic else '不限'}\n"
                    f"要求: 单人旁白，不包含对话角色标签；避免不当内容；结尾简短收束。"
                )
            elif request.podcast_type == "bedtime":
                age = request.audience_age if request.audience_age else 6
                original_prompt = (
                    f"语言: {request.language}\n"
                    f"任务: 生成儿童睡前故事播客独白，温柔舒缓，用词简单，时长约5-8分钟。\n"
                    f"主题: {request.topic if request.topic else '不限'}\n"
                    f"适龄: {age}岁\n"
                    f"要求: 单人旁白；积极、友善；结尾包含助眠提示。"
                )
            else:  # science
                original_prompt = (
                    f"语言: {request.language}\n"
                    f"任务: 生成科普型播客独白，结构为引入-解释-类比例子-总结-一个小测问题，时长约3-5分钟。\n"
                    f"主题: {request.topic if request.topic else '不限'}\n"
                    f"要求: 单人旁白；内容准确易懂；避免不当信息。"
                )
            
            # 添加反重复提示
            enhanced_prompt = create_anti_repetition_prompt(
                original_prompt=original_prompt,
                similar_scripts=request.similar_scripts,
                max_examples=3
            )
            
            # 重新生成脚本
            new_script_text = agent.model.generate_content(enhanced_prompt, temperature=0.9)  # 提高温度以增加创意
            
            # 保存新脚本
            ts = time.strftime("%Y%m%d_%H%M%S")
            out_dir = os.path.join("data", "output", "text")
            os.makedirs(out_dir, exist_ok=True)
            new_script_path = os.path.join(out_dir, f"{ts}_{filename_prefix}_broadcast_script_regenerated.txt")
            with open(new_script_path, "w", encoding="utf-8") as f:
                f.write(new_script_text)
            
            # 存储到向量数据库
            from backend.agents.similarity_checker import store_script_to_vector_db
            store_script_to_vector_db(
                script_text=new_script_text,
                podcast_type=request.podcast_type,
                topic=request.topic,
                script_path=new_script_path
            )
            
            # 生成音频
            audio_file = None
            if ENABLE_TTS and HAS_TTS_CREDENTIALS:
                try:
                    audio_file, _ = script_to_final_audio(new_script_path, voice_name=voice_name)
                except Exception as e:
                    print(f"生成音频失败: {e}")
            
            # 删除旧的待确认脚本
            if os.path.exists(request.script_path):
                try:
                    os.remove(request.script_path)
                except Exception:
                    pass
            
            return {
                "success": True,
                "regenerated": True,
                "script_path": new_script_path,
                "audio_path": audio_file,
                "message": "已重新生成脚本并生成音频"
            }
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"处理确认请求失败: {str(e)}")

# 启动服务器
if __name__ == "__main__":
    # 启动FastAPI服务器
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=5000,
        reload=True,
        log_level="info",
        reload_dirs=[backend_dir]
    )
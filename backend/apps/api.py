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
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 导入项目模块
from backend.apps.chat import process_user_input, chat_memory, tools
from backend.apps.pipeline import PodcastPipeline
from backend.core.hot_topic import get_hot_topic
from backend.integrations.upload import upload_episode_to_buzzsprout

# 导入模型管理器
from backend.db.model_manager import model_manager

# 导入Prometheus指标监控
try:
    from backend.monitoring.prometheus import metrics, monitor_model_call, monitor_function_usage
    PROMETHEUS_AVAILABLE = True
except ImportError:
    print("警告：未找到prometheus_metrics模块，监控功能将不可用")
    PROMETHEUS_AVAILABLE = False

# 从.env文件加载环境变量
from dotenv import load_dotenv
load_dotenv()

# 获取模型名称
MODEL_NAME = os.getenv("MODEL_NAME", "gemini-2.5-flash")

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
        
        # 记录指标
        if PROMETHEUS_AVAILABLE:
            try:
                metrics.record_function_usage("chat_api")
                metrics.record_api_request("chat", duration, True)
            except Exception as e:
                print(f"记录指标失败: {e}")
        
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
        # 记录错误指标
        if PROMETHEUS_AVAILABLE:
            try:
                metrics.record_api_request("chat", 0, False)
            except Exception:
                pass
        
        raise HTTPException(status_code=500, detail=f"处理聊天请求失败: {str(e)}")

@app.get("/api/chat/stream")
async def chat_stream(message: str, type: str = "general", session_id: Optional[str] = None):
    try:
        print(f"收到流式聊天请求: message={message}, type={type}")
        sid = session_id or str(uuid.uuid4())
        chat_memory.add_message("user", message)
        contents = chat_memory.get_conversation_history()
        model = model_manager.get_model(MODEL_NAME)
        print(f"已获取模型: {MODEL_NAME}")
        
        # 立即发送一个初始响应，确保连接建立
        async def event_iter():
            # 发送初始连接确认事件
            yield "data: " + json.dumps({"type": "status", "text": "连接已建立，正在处理您的请求..."}) + "\n\n"
            
            full = ""
            print("开始流式响应")
            tool_name = None
            tool_args_buf = ""
            sent_start_status = False
            chosen_type = type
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
            
            try:
                print("开始流式生成内容")
                stream_result = model.stream_generate_with_tools(contents, tools)
                print(f"模型流生成器: {stream_result}")
                
                for ev in stream_result:
                    if not ev:
                        continue
                    print(f"收到事件: {ev}")
                    if isinstance(ev, dict):
                        if ev.get("type") == "token" and ev.get("text"):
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
                        elif ev.get("type") == "finish" and ev.get("reason") == "tool_calls":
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
                                    agent, voice_name, filename_prefix = get_agent_and_voice(chosen, MODEL_NAME)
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
                                            # 确保每次发送完整的事件
                                            event_data = json.dumps({"type": "token", "text": tok, "session_id": sid})
                                            print(f"发送token事件: {event_data}")
                                            yield f"data: {event_data}\n\n"
                                    print(f"{chosen}内容生成完成，长度: {len(script_text)}")
                                    ts = time.strftime("%Y%m%d_%H%M%S")
                                    out_dir = os.path.join("data", "output", "text")
                                    os.makedirs(out_dir, exist_ok=True)
                                    script_path = os.path.join(out_dir, f"{ts}_{filename_prefix}_broadcast_script.txt")
                                    with open(script_path, "w", encoding="utf-8") as f:
                                        f.write(script_text.strip())
                                    event_data = json.dumps({"type": "status", "text": "正在合成语音..."})
                                    print(f"发送status事件: {event_data}")
                                    yield f"data: {event_data}\n\n"
                                    final_audio, abs_script = script_to_final_audio(script_path, voice_name=voice_name)
                                    audio = final_audio
                                    script = abs_script
                                event_data = json.dumps({"type": "result", "audio": audio, "script": script})
                                print(f"发送result事件: {event_data}")
                                yield f"data: {event_data}\n\n"
                            except Exception as e:
                                event_data = json.dumps({"type": "error", "error": str(e)})
                                print(f"发送error事件: {event_data}")
                                yield f"data: {event_data}\n\n"
                            # 工具调用完成，发送工具完成信号（不是整个流完成）
                            event_data = json.dumps({"type": "tool_done", "session_id": sid})
                            print(f"发送tool_done事件: {event_data}")
                            yield f"data: {event_data}\n\n"
                            # 重置工具缓冲区，继续监听模型的后续输出
                            tool_name = None
                            tool_args_buf = ""
                            sent_start_status = False
                            # 不要 return，否则会关闭整个流；继续处理后续事件
                            continue
                    elif isinstance(ev, str):
                        full += ev
                        # 确保每次发送完整的事件
                        event_data = json.dumps({"type": "token", "text": ev, "session_id": sid})
                        print(f"发送token事件: {event_data}")
                        yield f"data: {event_data}\n\n"
                chat_memory.add_message("assistant", full)
                event_data = json.dumps({"type": "done", "session_id": sid})
                print(f"发送done事件: {event_data}")
                yield f"data: {event_data}\n\n"
            except Exception as e:
                print(f"流式生成过程中出错: {e}")
                import traceback
                traceback.print_exc()
                event_data = json.dumps({"type": "error", "error": str(e)})
                print(f"发送error事件: {event_data}")
                yield f"data: {event_data}\n\n"
        
        # 添加一个小的延迟，确保初始响应被发送
        import asyncio
        async def delayed_event_iter():
            # 立即发送初始事件
            yield "data: " + json.dumps({"type": "status", "text": "连接已建立，正在处理您的请求..."}) + "\n\n"
            # 等待一小段时间确保连接建立
            await asyncio.sleep(0.1)
            # 然后开始实际的事件流
            async for event in event_iter():
                yield event
                
        return StreamingResponse(
            delayed_event_iter(), 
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
async def get_chat_history():
    """获取聊天历史记录"""
    try:
        # 这里应该从数据库获取实际的聊天历史
        # 目前返回模拟数据
        mock_history = [
            {
                "id": "1",
                "title": "关于AI技术的讨论",
                "date": "2023-11-15 14:30",
                "type": "science",
                "message_count": 8
            },
            {
                "id": "2",
                "title": "科普播客内容生成",
                "date": "2023-11-14 16:45",
                "type": "science",
                "message_count": 12
            },
            {
                "id": "3",
                "title": "睡前故事创作",
                "date": "2023-11-13 10:20",
                "type": "bedtime",
                "message_count": 6
            },
            {
                "id": "4",
                "title": "笑话内容生成",
                "date": "2023-11-12 09:15",
                "type": "jokes",
                "message_count": 5
            },
        ]
        return {"history": mock_history}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取聊天历史失败: {str(e)}")

@app.get("/api/chat/history/{session_id}")
async def get_chat_session(session_id: str):
    """获取特定会话的聊天记录"""
    try:
        # 这里应该从数据库获取实际的会话记录
        # 目前返回模拟数据
        if session_id == "1":
            mock_messages = [
                {
                    "id": "1",
                    "type": "user",
                    "content": "请帮我生成一个关于人工智能的科普播客",
                    "timestamp": "14:30:00",
                },
                {
                    "id": "2",
                    "type": "ai",
                    "content": "好的，我来为您生成一个关于人工智能的科普播客。您希望重点介绍AI的哪个方面呢？比如：\n1. AI的发展历程\n2. 当前AI技术的应用\n3. AI的未来发展趋势\n4. AI的伦理问题",
                    "timestamp": "14:30:15",
                },
                {
                    "id": "3",
                    "type": "user",
                    "content": "我想了解AI在日常生活中的应用",
                    "timestamp": "14:31:00",
                },
                {
                    "id": "4",
                    "type": "ai",
                    "content": "AI在日常生活中的应用非常广泛，包括：\n\n1. 智能手机助手：如Siri、Google Assistant\n2. 推荐系统：电商平台、视频平台的个性化推荐\n3. 智能家居：语音控制家电、自动化场景\n4. 导航应用：实时路况分析、最优路线规划\n\n这些应用大大提高了我们的生活便利性...",
                    "timestamp": "14:31:20",
                },
            ]
            return {"messages": mock_messages}
        else:
            return {"messages": []}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取会话记录失败: {str(e)}")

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
        
        # 记录指标
        if PROMETHEUS_AVAILABLE:
            try:
                metrics.record_function_usage("generate_podcast_api")
            except Exception as e:
                print(f"记录指标失败: {e}")
        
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
            
            agent, voice_name, _ = get_agent_and_voice(podcast_type, MODEL_NAME, audience_age)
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
        
        # 记录指标
        if PROMETHEUS_AVAILABLE:
            try:
                metrics.record_function_usage(f"generate_{podcast_type}_podcast")
            except Exception as e:
                print(f"记录指标失败: {e}")
                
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
        db = _get_db_config()
        return {
            "database": {
                "host": db["host"],
                "port": db["port"],
                "username": db["user"],
                "password": "",
                "database": db["database"],
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取设置失败: {e}")

class SaveDatabaseSettings(BaseModel):
    host: str
    port: int
    username: str
    password: str | None = None
    database: str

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

# 启动服务器
if __name__ == "__main__":
    # 启动Prometheus指标服务器
    if PROMETHEUS_AVAILABLE:
        try:
            print("[Metrics] 正在启动Prometheus指标服务器...")
            metrics.start_server(port=8000)
            print("[Metrics] ✅ Prometheus指标服务器已启动在端口8000")
        except Exception as e:
            print(f"[Metrics] ⚠️ 启动指标服务器失败: {e}")
    
    # 启动FastAPI服务器
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=5000,
        reload=True,
        log_level="info"
    )
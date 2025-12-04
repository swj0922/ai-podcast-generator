"""
聊天路由模块
处理聊天相关的API端点
"""
import os
import sys
import uuid
import json
from datetime import datetime
from typing import Optional, Dict, Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse

# 添加项目根目录到系统路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.services.tool_service import tools
from backend.models.model_manager import model_manager
from backend.repositories.chat_history_repository import ChatHistoryRepository
from backend.repositories.model_usage_repository import ModelUsageRepository
from backend.core.settings_manager import settings_manager

# 初始化仓储
chat_history_repo = ChatHistoryRepository()
usage_tracker = ModelUsageRepository()

# 从settings_manager获取默认模型名称
ai_settings = settings_manager.get_ai_settings()
MODEL_NAME = ai_settings.get("model", "gemini-2.5-flash")

router = APIRouter(prefix="/api/chat")


class ChatMemory:
    def __init__(self):
        self.conversation_history = []
    def add_message(self, role, text):
        self.conversation_history.append({"role": role, "text": text})
    def get_conversation_history(self):
        return self.conversation_history
    def clear_history(self):
        self.conversation_history = []
    def get_last_exchange(self):
        if len(self.conversation_history) >= 2:
            return self.conversation_history[-2:]
        return self.conversation_history

chat_memory = ChatMemory()

@router.get("/stream")
async def chat_stream(message: str, type: str, session_id: Optional[str] = None, chat_id: Optional[int] = None):
    """SSE流式聊天端点"""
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
        
        # 如果存在chat_id,加载历史消息
        messages_list = []
        if current_chat_id:
            try:
                print(f"📖 [API] 加载历史消息,chat_id={current_chat_id}")
                chat_detail = await chat_history_repo.get_chat_detail(current_chat_id)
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
        
        # 获取对话历史
        contents = chat_memory.get_conversation_history()
        
        # 从设置管理器获取最新的模型名称
        ai_settings = settings_manager.get_ai_settings()
        current_model_name = ai_settings.get("model") or MODEL_NAME
        model = model_manager.get_model(current_model_name)
        print(f"🤖 [API] 已获取模型: {current_model_name}")
        
        # 使用列表来存储current_chat_id,以便在闭包中修改
        chat_id_ref = [current_chat_id]
        
        async def event_iter():
            ai_settings_local = settings_manager.get_ai_settings()
            model_name_for_tracking = ai_settings_local.get("model") or MODEL_NAME
            
            # 发送初始连接确认事件
            yield "data: " + json.dumps({"type": "status", "text": "连接已建立,正在处理您的请求..."}) + "\n\n"
            
            full = ""
            tool_name = None
            tool_args_buf = ""
            sent_start_status = False
            chosen_type = type
            allowed_types = {"news", "jokes", "bedtime", "science"}
            if chosen_type not in allowed_types:
                chosen_type = "science"
            
            try:
                stream_result = model.stream_generate_with_tools(contents, tools)
                stream_ended = False
                tool_call_occurred = False
                tool_result_text = ""
                error_text = ""
                
                # 处理初始流
                async for ev in stream_result:
                    if not ev:
                        continue
                    if isinstance(ev, dict):
                        if ev.get("type") == "finish" and ev.get("reason") == "tool_calls":
                            tool_call_occurred = True
                            break
                        elif ev.get("type") == "finish":
                            stream_ended = True
                        elif ev.get("type") == "error":
                            error_text = ev.get("error") or ev.get("text") or ""
                            yield f"data: {json.dumps({'type': 'error', 'error': error_text, 'session_id': sid})}\n\n"
                            stream_ended = True
                            break
                        elif ev.get("type") == "token" and ev.get("text"):
                            text = ev.get("text")
                            full += text
                            event_data = json.dumps({"type": "token", "text": text, "session_id": sid})
                            yield f"data: {event_data}\n\n"
                        elif ev.get("type") == "tool_delta":
                            if not sent_start_status:
                                sent_start_status = True
                                yield f"data: {json.dumps({'type': 'status', 'text': '正在处理您的请求...', 'session_id': sid})}\n\n"
                            if ev.get("name"):
                                tool_name = ev.get("name")
                            if ev.get("arguments"):
                                tool_args_buf += ev.get("arguments")
                    elif isinstance(ev, str):
                        full += ev
                        yield f"data: {json.dumps({'type': 'token', 'text': ev, 'session_id': sid})}\n\n"
                
                if (not full) and (not tool_call_occurred):
                    try:
                        if error_text:
                            yield f"data: {json.dumps({'type': 'status', 'text': '模型调用失败，切换到非工具调用生成模式', 'session_id': sid})}\n\n"
                        async for tok in model.stream_generate_content(message):
                            if tok:
                                full += tok
                                yield f"data: {json.dumps({'type': 'token', 'text': tok, 'session_id': sid})}\n\n"
                        stream_ended = True
                    except Exception as e2:
                        yield f"data: {json.dumps({'type': 'error', 'error': str(e2), 'session_id': sid})}\n\n"
                        stream_ended = True

                # 如果发生了工具调用
                if tool_call_occurred:
                    func = tool_name or "generate_podcast"
                    func_args = {}
                    if tool_args_buf:
                        try:
                            func_args = json.loads(tool_args_buf)
                        except Exception:
                            func_args = {}
                    
                    if func == "generate_podcast":
                        func_args["type"] = chosen_type
                    
                    from backend.services.tool_service import tool_service
                    
                    tool_result_text = ""
                    async for event in tool_service.execute_tool(func, func_args, sid):
                        if event.startswith("data: "):
                            try:
                                data = json.loads(event[6:])
                                if data.get("type") == "token" and data.get("text"):
                                    tool_result_text += data.get("text")
                                elif data.get("type") == "result" and data.get("text"):
                                    tool_result_text = data.get("text")
                            except:
                                pass
                        yield event
                    
                    if full:
                        chat_memory.add_message("assistant", full)
                    elif tool_result_text:
                        full = tool_result_text
                        chat_memory.add_message("assistant", tool_result_text)
                    
                    yield f"data: {json.dumps({'type': 'tool_done', 'session_id': sid})}\n\n"
                    stream_ended = True
                else:
                    if not stream_ended:
                        stream_ended = True
                
                end_time = datetime.now()
                
                # 添加AI回复到消息列表
                if full or tool_call_occurred:
                    ai_msg = {
                        "type": "ai",
                        "content": full if full else "(工具调用完成,但无文本回复)",
                        "timestamp": datetime.now().strftime("%H:%M:%S")
                    }
                    messages_list.append(ai_msg)
                    chat_memory.add_message("assistant", full if full else "(工具调用完成,但无文本回复)")
                
                # 保存聊天记录
                try:
                    title = message[:8] if message else "新对话"
                    if len(message) > 8:
                        title += "..."
                    
                    saved_chat_id = await chat_history_repo.create_or_update_chat(
                        user_id=user_id,
                        title=title,
                        messages=messages_list,
                        chat_id=chat_id_ref[0],
                        chat_type=chosen_type
                    )
                    chat_id_ref[0] = saved_chat_id
                    # 保存完聊天记录后将id返回给前端
                    yield f"data: {json.dumps({'type': 'chat_id', 'chat_id': saved_chat_id, 'session_id': sid})}\n\n"
                except Exception as save_error:
                    print(f"❌ [CHAT_STREAM] 保存聊天记录失败: {save_error}")
                
                # 记录模型使用情况
                try:
                    prompt_text = ""
                    for content in contents:
                        role = content.get("role", "")
                        text = content.get("text", "")
                        if text:
                            prompt_text += f"{role}: {text}\\n"
                    prompt_tokens = len(prompt_text) if prompt_text else len(message)
                    completion_tokens = len(full) if full else 0
                    total_tokens = prompt_tokens + completion_tokens
                    
                    await usage_tracker.log_model_usage(
                        model_name=model_name_for_tracking,
                        start_time=start_time,
                        end_time=end_time,
                        usage_metadata={
                            'prompt_tokens': prompt_tokens,
                            'completion_tokens': completion_tokens,
                            'total_tokens': total_tokens
                        },
                        user_input=message[:500] if len(message) > 500 else message,
                        model_response=full[:1000] if len(full) > 1000 else full,
                        function_call=""
                    )
                except Exception as usage_error:
                    print(f"❌ [CHAT_STREAM] 记录模型使用情况失败: {usage_error}")
                
                yield f"data: {json.dumps({'type': 'done', 'session_id': sid})}\n\n"
            except Exception as e:
                print(f"❌ [CHAT_STREAM] 流式生成过程中出错: {e}")
                import traceback
                traceback.print_exc()
                yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"
        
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


@router.get("/history")
async def get_chat_history(page: int = 1, page_size: int = 20, user_id: str = "default"):
    """获取聊天历史记录列表(分页)"""
    try:
        result = await chat_history_repo.get_chat_list(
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


@router.get("/history/{session_id}")
async def get_chat_session(session_id: str):
    """获取特定会话的聊天记录"""
    try:
        chat_id = int(session_id)
        chat_detail = await chat_history_repo.get_chat_detail(chat_id)
        
        if not chat_detail:
            raise HTTPException(status_code=404, detail="聊天记录不存在")
        
        # 格式化消息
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


@router.post("/history/save")
async def save_chat_history(request: Dict[str, Any]):
    """保存聊天记录"""
    try:
        user_id = request.get("user_id", "default")
        title = request.get("title", "新对话")
        messages = request.get("messages", [])
        chat_id = request.get("chat_id")
        
        if not messages:
            raise HTTPException(status_code=400, detail="消息列表不能为空")
        
        result_id = await chat_history_repo.create_or_update_chat(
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


@router.delete("/history/{chat_id}")
async def delete_chat_history(chat_id: int, hard_delete: bool = True):
    """删除聊天记录"""
    try:
        success = await chat_history_repo.delete_chat(chat_id, hard_delete=hard_delete)
        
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


@router.delete("/history")
async def delete_chat_histories(request: Dict[str, Any]):
    """批量删除聊天记录"""
    try:
        chat_ids = request.get("chat_ids", [])
        hard_delete = request.get("hard_delete", True)
        
        if not chat_ids:
            raise HTTPException(status_code=400, detail="聊天记录ID列表不能为空")
        
        try:
            chat_ids_int = [int(cid) for cid in chat_ids]
        except ValueError:
            raise HTTPException(status_code=400, detail="无效的聊天记录ID")
        
        count = await chat_history_repo.delete_chats(chat_ids_int, hard_delete=hard_delete)
        
        return {
            "success": True,
            "deleted_count": count,
            "message": f"成功删除 {count} 条聊天记录"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量删除聊天记录失败: {str(e)}")

'''
当前端应用从不同域名访问这个流式聊天API时，浏览器会先发送OPTIONS请求进行预检，
这个处理器就是用来响应这些预检请求的，确保跨域请求能够正常进行。
'''
@router.options("/stream")
async def chat_stream_options():
    """处理预检请求"""
    return JSONResponse(
        content={"message": "OK"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, OPTIONS",
            "Access-Control-Allow-Headers": "Accept, Content-Type",
            "Access-Control-Allow-Credentials": "true",
        }
    )



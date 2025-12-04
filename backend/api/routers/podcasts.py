"""
播客路由模块
"""
import os
import sys
import uuid
from typing import Optional, List
import json
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.repositories.job_repository import JobRepository
from backend.agents.paper.agent import PaperAgent
from backend.core.settings_manager import settings_manager

job_repo = JobRepository()

router = APIRouter(prefix="/api/podcasts")


class PodcastGenerateRequest(BaseModel):
    topic: str = Field(..., description="播客主题")
    type: str = Field(..., description="播客类型: news, jokes, bedtime, science")
    language: str = Field(default="chinese", description="语言: chinese, english")
    description: Optional[str] = Field(None, description="详细描述")


class PodcastInfo(BaseModel):
    id: str
    title: str
    type: str
    status: str
    duration: Optional[str] = None
    created_at: str
    audio_file: Optional[str] = None
    script_file: Optional[str] = None


@router.post("/generate")
async def generate_podcast(request: PodcastGenerateRequest, background_tasks: BackgroundTasks):
    """生成播客接口,异步处理"""
    try:
        podcast_id = str(uuid.uuid4())
        
        await job_repo.create_job(
            job_id=podcast_id,
            topic=request.topic,
            type=request.type,
            language=request.language,
            description=request.description
        )
        
        # TODO: 添加后台任务处理
        # background_tasks.add_task(process_podcast_generation, ...)
        
        return {
            "podcast_id": podcast_id,
            "status": "处理中",
            "message": "播客生成任务已启动,请稍候查看结果"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"启动播客生成任务失败: {str(e)}")


@router.get("", response_model=List[PodcastInfo])
async def get_podcasts():
    """获取播客列表"""
    try:
        jobs = await job_repo.get_all_jobs()
        podcast_list = [PodcastInfo(**job) for job in jobs]
        return podcast_list
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取播客列表失败: {str(e)}")


@router.get("/{podcast_id}")
async def get_podcast(podcast_id: str):
    """获取特定播客详情"""
    job = await job_repo.get_job(podcast_id)
    if not job:
        raise HTTPException(status_code=404, detail="播客不存在")
    return job


@router.delete("/{podcast_id}")
async def delete_podcast(podcast_id: str):
    """删除播客"""
    job = await job_repo.get_job(podcast_id)
    if not job:
        raise HTTPException(status_code=404, detail="播客不存在")
    
    try:
        if not await job_repo.delete_job(podcast_id):
            raise HTTPException(status_code=500, detail="删除播客失败")
        return {"message": "播客删除成功"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除播客失败: {str(e)}")


@router.get("/stream/paper")
async def stream_paper_podcast(pdf_path: str):
    """流式生成论文播客"""
    if not os.path.exists(pdf_path):
        raise HTTPException(status_code=404, detail="PDF文件不存在")
    
    ai_settings = settings_manager.get_ai_settings()
    model_name = ai_settings.get("model", "gemini-2.5-flash")
    agent = PaperAgent(model_name)
    
    async def event_generator():
        try:
            async for event in agent.run_streaming(pdf_path, "chinese"):
                if isinstance(event, dict):
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                else:
                    # Text chunk
                    yield f"data: {json.dumps({'type': 'token', 'text': event}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'error': str(e)}, ensure_ascii=False)}\n\n"
            
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
        }
    )

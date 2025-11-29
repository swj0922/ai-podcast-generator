"""
播客路由模块 - 简化版,从原api.py提取核心功能
"""
import os
import sys
import uuid
from typing import Optional, List
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.repositories.job_repository import JobRepository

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
        
        job_repo.create_job(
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


@router.get("/{podcast_id}/progress")
async def get_podcast_progress(podcast_id: str):
    """获取播客生成进度"""
    job = job_repo.get_job(podcast_id)
    if not job:
        raise HTTPException(status_code=404, detail="播客不存在")
    
    return {
        "podcast_id": podcast_id,
        "status": job["status"],
        "progress": job.get("progress", 0),
        "error": job.get("error")
    }


@router.get("", response_model=List[PodcastInfo])
async def get_podcasts():
    """获取播客列表"""
    try:
        jobs = job_repo.get_all_jobs()
        podcast_list = [PodcastInfo(**job) for job in jobs]
        return podcast_list
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取播客列表失败: {str(e)}")


@router.get("/{podcast_id}")
async def get_podcast(podcast_id: str):
    """获取特定播客详情"""
    job = job_repo.get_job(podcast_id)
    if not job:
        raise HTTPException(status_code=404, detail="播客不存在")
    return job


@router.delete("/{podcast_id}")
async def delete_podcast(podcast_id: str):
    """删除播客"""
    job = job_repo.get_job(podcast_id)
    if not job:
        raise HTTPException(status_code=404, detail="播客不存在")
    
    try:
        if not job_repo.delete_job(podcast_id):
            raise HTTPException(status_code=500, detail="删除播客失败")
        return {"message": "播客删除成功"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除播客失败: {str(e)}")

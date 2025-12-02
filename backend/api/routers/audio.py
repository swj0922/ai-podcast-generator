"""
音频路由模块
处理音频文件管理和TTS合成相关的API端点
"""
import os
import sys
import hashlib
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.repositories.job_repository import JobRepository
from backend.repositories.audio_repository import AudioRepository
from backend.core.utils import get_media_type_by_ext

job_repo = JobRepository()
audio_repo = AudioRepository()

router = APIRouter(prefix="/api")

 


class AudioFileInfo(BaseModel):
    id: str = Field(..., description="文件ID")
    filename: str = Field(..., description="文件名")
    size: str = Field(..., description="文件大小")
    duration: str = Field(..., description="音频时长")
    created_at: str = Field(..., description="创建时间")
    podcast_id: str = Field(..., description="关联的播客ID")
    podcast_title: str = Field(..., description="关联的播客标题")


async def ensure_scanned_audio_files():
    try:
        output_dir = os.path.join("output", "audio")
        if not os.path.exists(output_dir):
            return
        jobs = []
        try:
            jobs = await job_repo.get_all_jobs(limit=200)
        except Exception:
            jobs = []
        for fname in os.listdir(output_dir):
            if not (fname.lower().endswith('.wav') or fname.lower().endswith('.pcm')):
                continue
            fpath = os.path.join(output_dir, fname)
            if not os.path.isfile(fpath):
                continue
            fid = hashlib.md5(fpath.encode('utf-8')).hexdigest()
            size_bytes = 0
            try:
                size_bytes = os.path.getsize(fpath)
            except Exception:
                size_bytes = 0
            created_dt = None
            try:
                created_dt = datetime.fromtimestamp(os.path.getmtime(fpath))
            except Exception:
                created_dt = datetime.now()
            podcast_id = ''
            podcast_title = ''
            try:
                for job in jobs:
                    if job.get('audio_file') == fpath:
                        podcast_id = job.get('id', '')
                        podcast_title = job.get('title', '')
                        break
            except Exception:
                pass
            try:
                await audio_repo.upsert_audio_file(
                    id=fid,
                    filename=fname,
                    file_path=fpath,
                    size_bytes=size_bytes,
                    created_at=created_dt,
                    podcast_id=podcast_id,
                    podcast_title=podcast_title,
                )
            except Exception:
                pass
    except Exception as e:
        print(f"扫描音频文件失败: {e}")


@router.get("/audio-files", response_model=List[AudioFileInfo])
async def get_audio_files():
    """获取音频文件列表"""
    try:
        await ensure_scanned_audio_files()
        rows = await audio_repo.get_audio_files(limit=1000)
        results: List[AudioFileInfo] = []
        for row in rows:
            size_str = f"{(row.get('size_bytes') or 0) / (1024*1024):.2f} MB"
            created_at_str = row.get('created_at') or ''
            results.append(
                AudioFileInfo(
                    id=row.get('id', ''),
                    filename=row.get('filename', ''),
                    size=size_str,
                    duration='未知',
                    created_at=created_at_str,
                    podcast_id=row.get('podcast_id', ''),
                    podcast_title=row.get('podcast_title', ''),
                )
            )
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取音频文件列表失败: {str(e)}")


@router.get("/audio-files/{audio_id}")
async def get_audio_file(audio_id: str):
    """下载音频文件"""
    audio = await audio_repo.get_audio_file(audio_id)
    if not audio:
        raise HTTPException(status_code=404, detail="音频文件不存在")
    file_path = audio.get("file_path")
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
        filename=audio.get("filename") or os.path.basename(file_path),
        media_type=media_type
    )


@router.delete("/audio-files/{audio_id}")
async def delete_audio_file(audio_id: str):
    """删除音频文件"""
    audio = audio_repo.get_audio_file(audio_id)
    if not audio:
        raise HTTPException(status_code=404, detail="音频文件不存在")
    try:
        file_path = audio.get("file_path")
        try:
            if file_path and os.path.exists(file_path):
                os.remove(file_path)
        except Exception:
            pass
        try:
            audio_repo.delete_audio(audio_id)
        except Exception:
            pass
        return {"message": "音频文件已删除"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除音频文件失败: {str(e)}")


@router.get("/stream-audio")
async def stream_audio(path: str):
    """流式传输音频文件"""
    if not path or not os.path.exists(path):
        raise HTTPException(status_code=404, detail="音频文件不存在")
    
    media_type = get_media_type_by_ext(path)
    
    return FileResponse(
        path=path,
        media_type=media_type,
        headers={
            "Accept-Ranges": "bytes"
        }
    )


@router.get("/download-audio")
async def download_audio(path: str):
    """下载音频文件"""
    if not path or not os.path.exists(path):
        raise HTTPException(status_code=404, detail="音频文件不存在")
    
    filename = os.path.basename(path)
    media_type = get_media_type_by_ext(path)
    
    return FileResponse(
        path=path,
        filename=filename,
        media_type=media_type
    )


@router.get("/view-script")
async def view_script(path: str):
    """
    音频下载完成后，音频播放器下方有两个按钮："下载"和"脚本"，
    点击"脚本"按钮后，查看脚本内容
    """
    if not path or not os.path.exists(path):
        raise HTTPException(status_code=404, detail="脚本文件不存在")
    
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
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


class SynthesizeAudioRequest(BaseModel):
    script_path: Optional[str] = Field(default=None, description="脚本文件路径")
    text: Optional[str] = Field(default=None, description="直接提供的脚本文本")
    type: Optional[str] = Field(default=None, description="播客类型")
    voice_name: Optional[str] = Field(default=None, description="指定的发音人名称")


@router.post("/audio/synthesize")
async def synthesize_audio(request: SynthesizeAudioRequest):
    """合成音频"""
    try:
        from backend.core.settings_manager import settings_manager
        from backend.core.utils import select_voice_name
        
        tts_cfg = settings_manager.get_tts_config()
        voice_name = request.voice_name or select_voice_name(request.type, tts_cfg)
        
        if request.text and request.text.strip():
            # TODO: 实现文本转音频
            return {
                "success": True,
                "audio_path": None,
                "script_path": None,
                "voice_name": voice_name,
                "message": "文本转音频功能待实现"
            }
        
        if request.script_path:
            if not os.path.exists(request.script_path):
                raise HTTPException(status_code=404, detail="脚本文件不存在")
            # TODO: 实现脚本转音频
            return {
                "success": True,
                "audio_path": None,
                "script_path": request.script_path,
                "voice_name": voice_name,
                "message": "脚本转音频功能待实现"
            }
        
        raise HTTPException(status_code=400, detail="缺少文本或脚本路径")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"合成音频失败: {str(e)}")

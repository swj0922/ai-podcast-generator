"""
脚本路由模块
"""
import os
import sys
from typing import Optional
from fastapi import APIRouter, HTTPException

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.repositories.script_repository import ScriptRepository

script_repo = ScriptRepository()

router = APIRouter(prefix="/api/scripts")


@router.get("")
async def get_scripts(script_type: Optional[str] = None, page: int = 1, page_size: int = 50):
    """获取脚本列表"""
    try:
        result = await script_repo.get_scripts_by_type(
            script_type=script_type,
            page=page,
            page_size=page_size
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取脚本列表失败: {str(e)}")


@router.get("/{script_id}")
async def get_script_detail(script_id: int):
    """获取脚本详情"""
    try:
        script = await script_repo.get_script_detail(script_id)
        if not script:
            raise HTTPException(status_code=404, detail="脚本不存在")
        return script
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取脚本详情失败: {str(e)}")


@router.delete("/{script_id}")
async def delete_script(script_id: int):
    """删除脚本"""
    try:
        success = await script_repo.delete_script(script_id, hard_delete=True)
        if not success:
            raise HTTPException(status_code=404, detail="脚本不存在或已被删除")
        return {"success": True, "message": "脚本已删除"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除脚本失败: {str(e)}")


@router.get("/statistics")
async def get_script_statistics():
    """获取脚本统计信息"""
    try:
        stats = await script_repo.get_script_statistics()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取脚本统计信息失败: {str(e)}")

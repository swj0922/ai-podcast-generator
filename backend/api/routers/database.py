"""
数据库路由模块
处理数据库管理相关的API端点
"""
import os
import sys
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import asyncmy
from asyncmy.cursors import DictCursor
from asyncmy.errors import Error

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.core.config import get_db_config_dict

router = APIRouter(prefix="/api/database")


class DBConfig(BaseModel):
    host: Optional[str] = None
    port: Optional[int] = None
    user: Optional[str] = None
    password: Optional[str] = None
    database: Optional[str] = None


class QueryRequest(BaseModel):
    query: str


def _get_db_config(cfg: Optional[DBConfig] = None) -> Dict[str, Any]:
    """获取数据库配置"""
    base_config = get_db_config_dict()
    if cfg:
        if cfg.host:
            base_config["host"] = cfg.host
        if cfg.port:
            base_config["port"] = cfg.port
        if cfg.user:
            base_config["user"] = cfg.user
        if cfg.password is not None:
            base_config["password"] = cfg.password
        if cfg.database:
            base_config["database"] = cfg.database
    
    # 适配 asyncmy 参数
    if 'connection_timeout' in base_config:
        base_config['connect_timeout'] = base_config.pop('connection_timeout')
        
    return base_config


@router.post("/connect")
async def database_connect(cfg: Optional[DBConfig] = None):
    """测试数据库连接"""
    try:
        config = _get_db_config(cfg)
        conn = await asyncmy.connect(**config)
        async with conn.cursor() as cur:
            await cur.execute("SHOW TABLES")
            result = await cur.fetchall()
            tables = [r[0] for r in result]
        
        await conn.ensure_closed()
        sanitized = {**config, "password": None}
        return {"connected": True, "tables": tables, "config": sanitized}
    except Error as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/tables")
async def list_tables():
    """列出所有表"""
    try:
        config = _get_db_config()
        conn = await asyncmy.connect(**config)
        async with conn.cursor() as cur:
            await cur.execute("SHOW TABLES")
            result = await cur.fetchall()
            tables = [r[0] for r in result]
        
        await conn.ensure_closed()
        return {"tables": tables}
    except Error as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/tables/{table_name}")
async def get_table_data(table_name: str, limit: int = 100):
    """获取表数据"""
    try:
        config = _get_db_config()
        conn = await asyncmy.connect(**config)
        async with conn.cursor() as cur:
            await cur.execute(f"DESCRIBE `{table_name}`")
            schema_rows = await cur.fetchall()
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
        
        # use DictCursor for data
        async with conn.cursor(cursor=DictCursor) as cur:
            await cur.execute(f"SELECT * FROM `{table_name}` LIMIT %s", (limit,))
            rows = await cur.fetchall()
            data = rows # rows are already dicts
            
        await conn.ensure_closed()
        return {"schema": schema, "data": data}
    except Error as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/query")
async def execute_query(req: QueryRequest):
    """执行SQL查询"""
    q = (req.query or "").strip()
    if not q:
        raise HTTPException(status_code=400, detail="查询语句不能为空")
    if not q.lower().startswith("select"):
        raise HTTPException(status_code=400, detail="仅允许执行SELECT查询")
    try:
        config = _get_db_config()
        conn = await asyncmy.connect(**config)
        async with conn.cursor(cursor=DictCursor) as cur:
            await cur.execute(q)
            rows = await cur.fetchall()
            data = rows
        
        await conn.ensure_closed()
        return {"data": data}
    except Error as e:
        raise HTTPException(status_code=400, detail=str(e))

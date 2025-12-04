"""
脚本仓储模块,用于存储和管理播客脚本
"""
from datetime import datetime
from typing import Dict, Any, Optional, List
from asyncmy.errors import Error
from asyncmy.cursors import DictCursor
from backend.repositories.base_repository import BaseRepository


class ScriptRepository(BaseRepository):
    """脚本仓储"""
    
    def __init__(self):
        """初始化脚本仓储"""
        super().__init__()
        # 表创建移至 _create_table_if_not_exists，由基类按需调用
    
    async def _create_table_if_not_exists(self):
        """如果表不存在,则创建表"""
        try:
            pool = await self.db_provider.get_pool()
            async with pool.acquire() as conn:
                async with conn.cursor(cursor=DictCursor) as cursor:
                    # 创建脚本表
                    create_table_query = """
                    CREATE TABLE IF NOT EXISTS podcast_scripts (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        script_type VARCHAR(50) NOT NULL COMMENT '脚本类型: news, jokes, bedtime, science',
                        topic VARCHAR(500) NOT NULL COMMENT '播客主题',
                        script_content LONGTEXT NOT NULL COMMENT '脚本内容',
                        script_path VARCHAR(1000) COMMENT '脚本文件路径',
                        language VARCHAR(20) DEFAULT 'chinese' COMMENT '语言',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
                        deleted_at TIMESTAMP NULL COMMENT '删除时间',
                        INDEX idx_script_type (script_type),
                        INDEX idx_created_at (created_at),
                        INDEX idx_deleted_at (deleted_at)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                    """
                    await cursor.execute(create_table_query)
                
                await conn.commit()
            
        except Error as e:
            print(f"创建脚本表时出错: {e}")
            raise
    
    async def save_script(self, 
                   script_type: str,
                   topic: str,
                   script_content: str,
                   script_path: Optional[str] = None,
                   language: str = 'chinese') -> int:
        """保存脚本到数据库"""
        try:
            print(f"🔵 [ScriptRepository] 保存脚本: type={script_type}, topic={topic[:50]}...")
            
            async with (await self._get_connection()) as conn:
                async with conn.cursor(cursor=DictCursor) as cursor:
                    insert_query = """
                    INSERT INTO podcast_scripts (script_type, topic, script_content, script_path, language)
                    VALUES (%s, %s, %s, %s, %s)
                    """
                    await cursor.execute(insert_query, (script_type, topic, script_content, script_path, language))
                    script_id = cursor.lastrowid
                
                await conn.commit()
            
            print(f"✅ [ScriptRepository] 脚本保存成功,ID: {script_id}")
            return script_id
            
        except Error as e:
            print(f"❌ [ScriptRepository] 保存脚本时出错: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    async def get_scripts_by_type(self, 
                           script_type: Optional[str] = None,
                           page: int = 1,
                           page_size: int = 50) -> Dict[str, Any]:
        """获取脚本列表(可按类型筛选)"""
        try:
            async with (await self._get_connection()) as conn:
                async with conn.cursor(cursor=DictCursor) as cursor: # asyncmy default cursor is DictCursor if pool created with it? No, pool created with DictCursor returns connections that produce DictCursors by default?
                    # I set cursorclass=DictCursor in DbConnectionProvider.get_pool. So default cursor is DictCursor.
                    
                    offset = (page - 1) * page_size
                    where_clause = "WHERE deleted_at IS NULL"
                    params = []
                    
                    if script_type:
                        where_clause += " AND script_type = %s"
                        params.append(script_type)
                    
                    count_query = f"SELECT COUNT(*) as total FROM podcast_scripts {where_clause}"
                    await cursor.execute(count_query, params)
                    result = await cursor.fetchone()
                    total = result['total']
                    
                    list_query = f"""
                    SELECT 
                        id, script_type, topic,
                        LEFT(script_content, 200) as content_preview,
                        script_path, language, created_at, updated_at
                    FROM podcast_scripts
                    {where_clause}
                    ORDER BY created_at DESC
                    LIMIT %s OFFSET %s
                    """
                    params.extend([page_size, offset])
                    await cursor.execute(list_query, params)
                    results = await cursor.fetchall()
                    
                    data = []
                    for row in results:
                        data.append({
                            "id": row['id'],
                            "type": row['script_type'],
                            "topic": row['topic'],
                            "content_preview": row['content_preview'],
                            "script_path": row['script_path'],
                            "language": row['language'],
                            "created_at": row['created_at'].strftime("%Y-%m-%d %H:%M:%S") if row['created_at'] else "",
                            "updated_at": row['updated_at'].strftime("%Y-%m-%d %H:%M:%S") if row['updated_at'] else ""
                        })
            
            return {"total": total, "page": page, "page_size": page_size, "data": data}
            
        except Error as e:
            print(f"获取脚本列表时出错: {e}")
            raise
    
    async def get_script_detail(self, script_id: int) -> Optional[Dict[str, Any]]:
        """获取脚本详情"""
        try:
            async with (await self._get_connection()) as conn:
                async with conn.cursor(cursor=DictCursor) as cursor:
                    query = """
                    SELECT id, script_type, topic, script_content, script_path, language, created_at, updated_at
                    FROM podcast_scripts
                    WHERE id = %s AND deleted_at IS NULL
                    """
                    await cursor.execute(query, (script_id,))
                    row = await cursor.fetchone()
                    
                    if not row:
                        return None
                    
                    result = {
                        "id": row['id'],
                        "type": row['script_type'],
                        "topic": row['topic'],
                        "content": row['script_content'],
                        "script_path": row['script_path'],
                        "language": row['language'],
                        "created_at": row['created_at'].isoformat() if row['created_at'] else "",
                        "updated_at": row['updated_at'].isoformat() if row['updated_at'] else ""
                    }
                    return result
            
        except Error as e:
            print(f"获取脚本详情时出错: {e}")
            raise
    
    async def delete_script(self, script_id: int, hard_delete: bool = True) -> bool:
        """删除脚本"""
        try:
            async with (await self._get_connection()) as conn:
                async with conn.cursor(cursor=DictCursor) as cursor:
                    if hard_delete:
                        delete_query = "DELETE FROM podcast_scripts WHERE id = %s"
                        await cursor.execute(delete_query, (script_id,))
                    else:
                        delete_query = """
                        UPDATE podcast_scripts 
                        SET deleted_at = NOW()
                        WHERE id = %s AND deleted_at IS NULL
                        """
                        await cursor.execute(delete_query, (script_id,))
                    
                    success = cursor.rowcount > 0
                
                await conn.commit()
            return success
            
        except Error as e:
            print(f"删除脚本时出错: {e}")
            raise
    
    async def get_script_statistics(self) -> Dict[str, int]:
        """获取脚本统计信息(按类型分组)"""
        try:
            async with (await self._get_connection()) as conn:
                async with conn.cursor(cursor=DictCursor) as cursor:
                    query = """
                    SELECT script_type, COUNT(*) as count
                    FROM podcast_scripts
                    WHERE deleted_at IS NULL
                    GROUP BY script_type
                    """
                    await cursor.execute(query)
                    results = await cursor.fetchall()
                    
                    stats = {}
                    for row in results:
                        stats[row['script_type']] = row['count']
                    
                    for script_type in ['news', 'jokes', 'bedtime', 'science']:
                        if script_type not in stats:
                            stats[script_type] = 0
                    
            return stats
            
        except Error as e:
            print(f"获取脚本统计信息时出错: {e}")
            raise


# 创建单例实例供外部使用
script_manager = ScriptRepository()

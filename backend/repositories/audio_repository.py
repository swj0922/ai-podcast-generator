from datetime import datetime
from typing import Optional, Dict, Any, List
from asyncmy.errors import Error
from asyncmy.cursors import DictCursor
from backend.repositories.base_repository import BaseRepository


class AudioRepository(BaseRepository):
    def __init__(self):
        super().__init__()
        # 表创建移至 _create_table_if_not_exists，由基类按需调用

    async def _create_table_if_not_exists(self):
        try:
            pool = await self.db_provider.get_pool()
            async with pool.acquire() as conn:
                async with conn.cursor(cursor=DictCursor) as cursor:
                    create_table_query = (
                        """
                        CREATE TABLE IF NOT EXISTS audio_files (
                            id VARCHAR(36) PRIMARY KEY,
                            filename VARCHAR(500) NOT NULL,
                            file_path VARCHAR(1000) NOT NULL,
                            size_bytes BIGINT DEFAULT 0,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                            podcast_id VARCHAR(36) NULL,
                            podcast_title VARCHAR(500) NULL,
                            INDEX idx_created_at (created_at),
                            INDEX idx_podcast_id (podcast_id)
                        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                        """
                    )
                    await cursor.execute(create_table_query)
                
                await conn.commit()
        except Error as e:
            print(f"创建音频表时出错: {e}")

    async def upsert_audio_file(
        self,
        id: str,
        filename: str,
        file_path: str,
        size_bytes: int,
        created_at: Optional[datetime] = None,
        podcast_id: Optional[str] = None,
        podcast_title: Optional[str] = None,
    ) -> None:
        try:
            async with (await self._get_connection()) as conn:
                async with conn.cursor(cursor=DictCursor) as cursor:
                    insert_query = (
                        """
                        INSERT INTO audio_files (
                            id, filename, file_path, size_bytes, created_at, podcast_id, podcast_title
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s) AS new_values
                        ON DUPLICATE KEY UPDATE
                            filename = new_values.filename,
                            file_path = new_values.file_path,
                            size_bytes = new_values.size_bytes,
                            podcast_id = new_values.podcast_id,
                            podcast_title = new_values.podcast_title
                        """
                    )
                    await cursor.execute(
                        insert_query,
                        (
                            id,
                            filename,
                            file_path,
                            size_bytes,
                            created_at or datetime.now(),
                            podcast_id,
                            podcast_title,
                        ),
                    )
                
                await conn.commit()
        except Error as e:
            print(f"保存音频文件记录失败: {e}")

    async def get_audio_files(self, limit: int = 200) -> List[Dict[str, Any]]:
        try:
            async with (await self._get_connection()) as conn:
                async with conn.cursor(cursor=DictCursor) as cursor:
                    query = (
                        """
                        SELECT id, filename, file_path, size_bytes, created_at, podcast_id, podcast_title
                        FROM audio_files
                        ORDER BY created_at DESC
                        LIMIT %s
                        """
                    )
                    await cursor.execute(query, (limit,))
                    rows = await cursor.fetchall()
                    
                    results: List[Dict[str, Any]] = []
                    for row in rows:
                        item: Dict[str, Any] = {
                            "id": row["id"],
                            "filename": row["filename"],
                            "file_path": row["file_path"],
                            "size_bytes": row.get("size_bytes") or 0,
                            "created_at": row["created_at"].isoformat() if row.get("created_at") else "",
                            "podcast_id": row.get("podcast_id") or "",
                            "podcast_title": row.get("podcast_title") or "",
                        }
                        results.append(item)
                    return results
        except Error as e:
            print(f"获取音频文件列表失败: {e}")
            return []

    async def get_audio_file(self, audio_id: str) -> Optional[Dict[str, Any]]:
        try:
            async with (await self._get_connection()) as conn:
                async with conn.cursor(cursor=DictCursor) as cursor:
                    query = (
                        """
                        SELECT id, filename, file_path, size_bytes, created_at, podcast_id, podcast_title
                        FROM audio_files
                        WHERE id = %s
                        """
                    )
                    await cursor.execute(query, (audio_id,))
                    row = await cursor.fetchone()
                    
                    if not row:
                        return None
                    return {
                        "id": row["id"],
                        "filename": row["filename"],
                        "file_path": row["file_path"],
                        "size_bytes": row.get("size_bytes") or 0,
                        "created_at": row["created_at"].isoformat() if row.get("created_at") else "",
                        "podcast_id": row.get("podcast_id") or "",
                        "podcast_title": row.get("podcast_title") or "",
                    }
        except Error as e:
            print(f"获取音频文件失败: {e}")
            return None

    async def delete_audio(self, audio_id: str) -> bool:
        try:
            async with (await self._get_connection()) as conn:
                async with conn.cursor(cursor=DictCursor) as cursor:
                    delete_query = "DELETE FROM audio_files WHERE id = %s"
                    await cursor.execute(delete_query, (audio_id,))
                    success = cursor.rowcount > 0
                
                await conn.commit()
            return success
        except Error as e:
            print(f"删除音频文件记录失败: {e}")
            return False


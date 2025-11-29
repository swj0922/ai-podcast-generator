"""
脚本仓储模块,用于存储和管理播客脚本
"""
from datetime import datetime
from typing import Dict, Any, Optional, List
import mysql.connector
from mysql.connector import Error
from backend.repositories.base_repository import BaseRepository


class ScriptRepository(BaseRepository):
    """脚本仓储"""
    
    def __init__(self):
        """初始化脚本仓储"""
        super().__init__()
        self._create_table_if_not_exists()
    
    def _create_table_if_not_exists(self):
        """如果表不存在,则创建表"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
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
            cursor.execute(create_table_query)
            conn.commit()
            cursor.close()
            
        except Error as e:
            print(f"创建脚本表时出错: {e}")
            raise
    
    def save_script(self, 
                   script_type: str,
                   topic: str,
                   script_content: str,
                   script_path: Optional[str] = None,
                   language: str = 'chinese') -> int:
        """保存脚本到数据库"""
        try:
            print(f"🔵 [ScriptRepository] 保存脚本: type={script_type}, topic={topic[:50]}...")
            
            conn = self._get_connection()
            cursor = conn.cursor()
            
            insert_query = """
            INSERT INTO podcast_scripts (script_type, topic, script_content, script_path, language)
            VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(insert_query, (script_type, topic, script_content, script_path, language))
            conn.commit()
            script_id = cursor.lastrowid
            cursor.close()
            
            print(f"✅ [ScriptRepository] 脚本保存成功,ID: {script_id}")
            return script_id
            
        except Error as e:
            print(f"❌ [ScriptRepository] 保存脚本时出错: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    def get_scripts_by_type(self, 
                           script_type: Optional[str] = None,
                           page: int = 1,
                           page_size: int = 50) -> Dict[str, Any]:
        """获取脚本列表(可按类型筛选)"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor(dictionary=True)
            
            offset = (page - 1) * page_size
            where_clause = "WHERE deleted_at IS NULL"
            params = []
            
            if script_type:
                where_clause += " AND script_type = %s"
                params.append(script_type)
            
            count_query = f"SELECT COUNT(*) as total FROM podcast_scripts {where_clause}"
            cursor.execute(count_query, params)
            total = cursor.fetchone()['total']
            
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
            cursor.execute(list_query, params)
            results = cursor.fetchall()
            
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
            
            cursor.close()
            return {"total": total, "page": page, "page_size": page_size, "data": data}
            
        except Error as e:
            print(f"获取脚本列表时出错: {e}")
            raise
    
    def get_script_detail(self, script_id: int) -> Optional[Dict[str, Any]]:
        """获取脚本详情"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor(dictionary=True)
            
            query = """
            SELECT id, script_type, topic, script_content, script_path, language, created_at, updated_at
            FROM podcast_scripts
            WHERE id = %s AND deleted_at IS NULL
            """
            cursor.execute(query, (script_id,))
            row = cursor.fetchone()
            
            if not row:
                cursor.close()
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
            
            cursor.close()
            return result
            
        except Error as e:
            print(f"获取脚本详情时出错: {e}")
            raise
    
    def delete_script(self, script_id: int, hard_delete: bool = True) -> bool:
        """删除脚本"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            if hard_delete:
                delete_query = "DELETE FROM podcast_scripts WHERE id = %s"
                cursor.execute(delete_query, (script_id,))
            else:
                delete_query = """
                UPDATE podcast_scripts 
                SET deleted_at = NOW()
                WHERE id = %s AND deleted_at IS NULL
                """
                cursor.execute(delete_query, (script_id,))
            
            conn.commit()
            success = cursor.rowcount > 0
            cursor.close()
            return success
            
        except Error as e:
            print(f"删除脚本时出错: {e}")
            raise
    
    def get_script_statistics(self) -> Dict[str, int]:
        """获取脚本统计信息(按类型分组)"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor(dictionary=True)
            
            query = """
            SELECT script_type, COUNT(*) as count
            FROM podcast_scripts
            WHERE deleted_at IS NULL
            GROUP BY script_type
            """
            cursor.execute(query)
            results = cursor.fetchall()
            
            stats = {}
            for row in results:
                stats[row['script_type']] = row['count']
            
            for script_type in ['news', 'jokes', 'bedtime', 'science']:
                if script_type not in stats:
                    stats[script_type] = 0
            
            cursor.close()
            return stats
            
        except Error as e:
            print(f"获取脚本统计信息时出错: {e}")
            raise


# 为了向后兼容,保留旧的类名和单例模式
ScriptManager = ScriptRepository

_script_manager_instance = None

def _get_script_manager():
    global _script_manager_instance
    if _script_manager_instance is None:
        _script_manager_instance = ScriptRepository()
    return _script_manager_instance

class ScriptManagerProxy:
    def __getattr__(self, name):
        return getattr(_get_script_manager(), name)
    
    def __repr__(self):
        return "<ScriptManagerProxy>"

script_manager = ScriptManagerProxy()

"""
脚本管理模块，用于存储和管理播客脚本
"""
import os
from datetime import datetime
from typing import Dict, Any, Optional, List
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class ScriptManager:
    """脚本管理器"""
    
    def __init__(self):
        """初始化数据库连接"""
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'user': os.getenv('DB_USER', 'root'),
            'password': os.getenv('DB_PASSWORD', ''),
            'database': os.getenv('DB_NAME', 'usage_information'),
            'port': int(os.getenv('DB_PORT', '3306')),
            'connection_timeout': int(os.getenv('DB_CONNECT_TIMEOUT', '5'))
        }
        self.connection = None
        self._create_database_if_not_exists()
        self._create_table_if_not_exists()
    
    def _create_database_if_not_exists(self):
        """如果数据库不存在，则创建数据库"""
        try:
            # 连接到MySQL服务器（不指定数据库）
            config = self.db_config.copy()
            database = config.pop('database')
            temp_connection = mysql.connector.connect(**config)
            cursor = temp_connection.cursor()
            
            # 创建数据库
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database}")
            temp_connection.commit()
            
            # 关闭连接
            cursor.close()
            temp_connection.close()
            
        except Error as e:
            print(f"创建数据库时出错: {e}")
            # 不抛出异常，允许使用已存在的数据库
    
    def _create_table_if_not_exists(self):
        """如果表不存在，则创建表"""
        try:
            self.connection = mysql.connector.connect(**self.db_config)
            cursor = self.connection.cursor()
            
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
            self.connection.commit()
            cursor.close()
            
        except Error as e:
            print(f"创建脚本表时出错: {e}")
            raise
    
    def _get_connection(self):
        """获取数据库连接"""
        try:
            # 检测是否连接
            if not self.connection or not self.connection.is_connected():
                self.connection = mysql.connector.connect(**self.db_config)
            else:
                try:
                    # 使用ping再检测一次
                    self.connection.ping(reconnect=True, attempts=1, delay=0)
                except Exception:
                    self.connection = mysql.connector.connect(**self.db_config)
            return self.connection
        except Error as e:
            print(f"数据库连接错误: {e}")
            raise
    
    def save_script(self, 
                   script_type: str,
                   topic: str,
                   script_content: str,
                   script_path: Optional[str] = None,
                   language: str = 'chinese') -> int:
        """
        保存脚本到数据库
        
        Args:
            script_type: 脚本类型 (news, jokes, bedtime, science)
            topic: 播客主题
            script_content: 脚本内容
            script_path: 脚本文件路径（可选）
            language: 语言，默认chinese
            
        Returns:
            脚本ID
        """
        try:
            print(f"🔵 [ScriptManager] 保存脚本: type={script_type}, topic={topic[:50]}...")
            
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
            
            print(f"✅ [ScriptManager] 脚本保存成功，ID: {script_id}")
            return script_id
            
        except Error as e:
            print(f"❌ [ScriptManager] 保存脚本时出错: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    def get_scripts_by_type(self, 
                           script_type: Optional[str] = None,
                           page: int = 1,
                           page_size: int = 50) -> Dict[str, Any]:
        """
        获取脚本列表（可按类型筛选）
        
        Args:
            script_type: 脚本类型，None表示获取所有类型
            page: 页码（从1开始）
            page_size: 每页数量
            
        Returns:
            {
                "total": 总记录数,
                "page": 当前页码,
                "page_size": 每页数量,
                "data": [{"id": 1, "type": "...", "topic": "...", "created_at": "...", ...}, ...]
            }
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor(dictionary=True)
            
            # 计算偏移量
            offset = (page - 1) * page_size
            
            # 构建查询条件
            where_clause = "WHERE deleted_at IS NULL"
            params = []
            
            if script_type:
                where_clause += " AND script_type = %s"
                params.append(script_type)
            
            # 获取总数
            count_query = f"SELECT COUNT(*) as total FROM podcast_scripts {where_clause}"
            cursor.execute(count_query, params)
            total = cursor.fetchone()['total']
            
            # 获取分页数据
            list_query = f"""
            SELECT 
                id,
                script_type,
                topic,
                LEFT(script_content, 200) as content_preview,
                script_path,
                language,
                created_at,
                updated_at
            FROM podcast_scripts
            {where_clause}
            ORDER BY created_at DESC
            LIMIT %s OFFSET %s
            """
            params.extend([page_size, offset])
            cursor.execute(list_query, params)
            results = cursor.fetchall()
            
            # 格式化结果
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
            
            return {
                "total": total,
                "page": page,
                "page_size": page_size,
                "data": data
            }
            
        except Error as e:
            print(f"获取脚本列表时出错: {e}")
            raise
    
    def get_script_detail(self, script_id: int) -> Optional[Dict[str, Any]]:
        """
        获取脚本详情
        
        Args:
            script_id: 脚本ID
            
        Returns:
            脚本详情字典或None
        """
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
        """
        删除脚本
        
        Args:
            script_id: 脚本ID
            hard_delete: 是否硬删除（True=物理删除，False=软删除）
            
        Returns:
            是否删除成功
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            if hard_delete:
                # 硬删除
                delete_query = "DELETE FROM podcast_scripts WHERE id = %s"
                cursor.execute(delete_query, (script_id,))
            else:
                # 软删除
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
        """
        获取脚本统计信息（按类型分组）
        
        Returns:
            {"news": 10, "jokes": 5, "bedtime": 8, "science": 12}
        """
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
            
            # 确保所有类型都有值
            for script_type in ['news', 'jokes', 'bedtime', 'science']:
                if script_type not in stats:
                    stats[script_type] = 0
            
            cursor.close()
            return stats
            
        except Error as e:
            print(f"获取脚本统计信息时出错: {e}")
            raise
    
    def close(self):
        """关闭数据库连接"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
    
    def __enter__(self):
        """支持上下文管理器"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文时关闭连接"""
        self.close()

_script_manager_instance = None

def _get_script_manager():
    global _script_manager_instance
    if _script_manager_instance is None:
        _script_manager_instance = ScriptManager()
    return _script_manager_instance

class ScriptManagerProxy:
    def __getattr__(self, name):
        return getattr(_get_script_manager(), name)
    
    def __repr__(self):
        return "<ScriptManagerProxy>"

script_manager = ScriptManagerProxy()






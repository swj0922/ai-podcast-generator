"""
聊天记录管理模块，用于存储和检索聊天历史记录
"""
import os
import json
from datetime import datetime
from typing import Dict, Any, Optional, List
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class ChatHistoryManager:
    """聊天记录管理器"""
    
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
            
            # 创建聊天记录表
            create_table_query = """
            CREATE TABLE IF NOT EXISTS chat_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id VARCHAR(100) DEFAULT 'default',
                title VARCHAR(500) NOT NULL,
                content LONGTEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                deleted_at TIMESTAMP NULL,
                INDEX idx_user_id (user_id),
                INDEX idx_created_at (created_at),
                INDEX idx_deleted_at (deleted_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
            cursor.execute(create_table_query)
            self.connection.commit()
            cursor.close()
            
        except Error as e:
            print(f"创建表时出错: {e}")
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
    
    def create_or_update_chat(self, 
                             user_id: str,
                             title: str,
                             messages: List[Dict[str, Any]],
                             chat_id: Optional[int] = None) -> int:
        """
        创建或更新聊天记录
        
        Args:
            user_id: 用户ID
            title: 对话标题
            messages: 消息列表，格式为 [{"type": "user|ai", "content": "...", "timestamp": "..."}, ...]
            chat_id: 对话id，如果提供，则更新该记录；否则创建新记录
            
        Returns:
            聊天记录ID
        """
        try:
            print(f"🔵 [ChatHistoryManager] 开始保存: user_id={user_id}, title={title}, messages_count={len(messages)}, chat_id={chat_id}")
            print(f"🔵 [ChatHistoryManager] 数据库配置: {self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}")
            
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # 将消息列表转换为JSON
            content_json = json.dumps(messages, ensure_ascii=False)
            print(f"🔵 [ChatHistoryManager] JSON内容长度: {len(content_json)} 字符")
            
            if chat_id:
                # 更新现有记录
                print(f"🔵 [ChatHistoryManager] 更新现有记录: chat_id={chat_id}")
                update_query = """
                UPDATE chat_history 
                SET title = %s, content = %s, updated_at = NOW()
                WHERE id = %s AND deleted_at IS NULL
                """
                cursor.execute(update_query, (title, content_json, chat_id))
                affected_rows = cursor.rowcount
                conn.commit()
                print(f"🔵 [ChatHistoryManager] 更新影响行数: {affected_rows}")
                result_id = chat_id
            else:
                # 创建新记录
                print(f"🔵 [ChatHistoryManager] 创建新记录")
                insert_query = """
                INSERT INTO chat_history (user_id, title, content)
                VALUES (%s, %s, %s)
                """
                cursor.execute(insert_query, (user_id, title, content_json))
                conn.commit()
                result_id = cursor.lastrowid
                print(f"🔵 [ChatHistoryManager] 新记录ID: {result_id}")
            
            cursor.close()
            print(f"✅ [ChatHistoryManager] 保存成功，返回ID: {result_id}")
            return result_id
            
        except Error as e:
            print(f"❌ [ChatHistoryManager] 创建/更新聊天记录时出错: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    def get_chat_list(self, 
                     user_id: str = 'default',
                     page: int = 1,
                     page_size: int = 20) -> Dict[str, Any]:
        """
        获取聊天记录列表（分页）
        
        Args:
            user_id: 用户ID
            page: 页码（从1开始）
            page_size: 每页数量
            
        Returns:
            {
                "total": 总记录数,
                "page": 当前页码,
                "page_size": 每页数量,
                "data": [{"id": 1, "title": "...", "updated_at": "...", "message_count": 5}, ...]
            }
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor(dictionary=True)
            
            # 计算偏移量
            offset = (page - 1) * page_size
            
            # 获取总数
            count_query = """
            SELECT COUNT(*) as total
            FROM chat_history
            WHERE user_id = %s AND deleted_at IS NULL
            """
            cursor.execute(count_query, (user_id,))
            # 获取查询结果的第一行，从该行中获取名为 "total" 的列值
            total = cursor.fetchone()['total']
            
            # 获取分页数据
            list_query = """
            SELECT 
                id,
                title,
                created_at,
                updated_at,
                content
            FROM chat_history
            WHERE user_id = %s AND deleted_at IS NULL
            ORDER BY updated_at DESC
            LIMIT %s OFFSET %s
            """
            cursor.execute(list_query, (user_id, page_size, offset))
            results = cursor.fetchall()
            
            # 格式化结果
            data = []
            for row in results:
                raw_content = row.get('content', '[]')
                try:
                    messages = json.loads(raw_content) if isinstance(raw_content, str) else (raw_content or [])
                except Exception:
                    messages = []
                msg_count = len(messages) if isinstance(messages, list) else 0
                chat_type = self._extract_type_from_messages(messages)
                data.append({
                    "id": str(row['id']),
                    "title": row['title'],
                    "date": row['updated_at'].strftime("%Y-%m-%d %H:%M") if row['updated_at'] else "",
                    "created_at": row['created_at'].strftime("%Y-%m-%d %H:%M") if row['created_at'] else "",
                    "message_count": msg_count,
                    "type": chat_type
                })
            
            cursor.close()
            
            return {
                "total": total,
                "page": page,
                "page_size": page_size,
                "data": data
            }
            
        except Error as e:
            print(f"获取聊天记录列表时出错: {e}")
            raise
    
    def get_chat_detail(self, chat_id: int) -> Optional[Dict[str, Any]]:
        """
        获取单条聊天记录的详细信息
        
        Args:
            chat_id: 聊天记录ID
            
        Returns:
            {
                "id": 1,
                "title": "...",
                "messages": [...],
                "created_at": "...",
                "updated_at": "..."
            } 或 None
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor(dictionary=True)
            
            query = """
            SELECT id, user_id, title, content, created_at, updated_at
            FROM chat_history
            WHERE id = %s AND deleted_at IS NULL
            """
            cursor.execute(query, (chat_id,))
            row = cursor.fetchone()
            
            if not row:
                cursor.close()
                return None
            
            # 聊天记录是以json格式存储的，解析JSON内容
            messages = json.loads(row['content']) if isinstance(row['content'], str) else row['content']
            
            result = {
                "id": row['id'],
                "user_id": row['user_id'],
                "title": row['title'],
                "messages": messages,
                "created_at": row['created_at'].isoformat() if row['created_at'] else "",
                "updated_at": row['updated_at'].isoformat() if row['updated_at'] else ""
            }
            
            cursor.close()
            return result
            
        except Error as e:
            print(f"获取聊天记录详情时出错: {e}")
            raise
    
    def delete_chat(self, chat_id: int, hard_delete: bool = True) -> bool:
        """
        删除聊天记录（软删除或硬删除）
        
        Args:
            chat_id: 聊天记录ID
            hard_delete: 是否硬删除（True=物理删除，False=软删除）
            
        Returns:
            是否删除成功
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            if hard_delete:
                # 硬删除
                delete_query = "DELETE FROM chat_history WHERE id = %s"
                cursor.execute(delete_query, (chat_id,))
            else:
                # 软删除
                delete_query = """
                UPDATE chat_history 
                SET deleted_at = NOW()
                WHERE id = %s AND deleted_at IS NULL
                """
                cursor.execute(delete_query, (chat_id,))
            
            conn.commit()
            # cursor.rowcount 最近一次 execute 操作影响的行数
            success = cursor.rowcount > 0
            cursor.close()
            
            return success
            
        except Error as e:
            print(f"删除聊天记录时出错: {e}")
            raise
    
    def delete_chats(self, chat_ids: List[int], hard_delete: bool = True) -> int:
        """
        批量删除聊天记录
        
        Args:
            chat_ids: 聊天记录ID列表
            hard_delete: 是否硬删除
            
        Returns:
            删除的记录数
        """
        try:
            if not chat_ids:
                return 0
            
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # 构建占位符
            placeholders = ','.join(['%s'] * len(chat_ids))
            
            if hard_delete:
                delete_query = f"DELETE FROM chat_history WHERE id IN ({placeholders})"
                cursor.execute(delete_query, chat_ids)
            else:
                delete_query = f"""
                UPDATE chat_history 
                SET deleted_at = NOW()
                WHERE id IN ({placeholders}) AND deleted_at IS NULL
                """
                cursor.execute(delete_query, chat_ids)
            
            conn.commit()
            count = cursor.rowcount
            cursor.close()
            
            return count
            
        except Error as e:
            print(f"批量删除聊天记录时出错: {e}")
            raise
    
    def _extract_type_from_messages(self, content: str) -> str:
        """从消息内容中提取类型（用于兼容现有前端）"""
        try:
            if isinstance(content, str):
                messages = json.loads(content)
            else:
                messages = content
            
            if not isinstance(messages, list):
                return "general"
            
            # 检查消息中是否包含特定关键词
            for msg in messages:
                content_text = msg.get('content', '').lower()
                if '科普' in content_text or 'science' in content_text:
                    return "science"
                elif '睡前' in content_text or 'bedtime' in content_text:
                    return "bedtime"
                elif '笑话' in content_text or 'joke' in content_text:
                    return "jokes"
            
            return "general"
        except:
            return "general"
    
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


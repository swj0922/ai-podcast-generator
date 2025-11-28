"""
任务管理模块，用于存储和管理播客生成任务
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

class JobManager:
    """任务管理器"""
    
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
        self._create_table_if_not_exists()
    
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

    def _create_table_if_not_exists(self):
        """如果表不存在，则创建表"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # 创建任务表
            create_table_query = """
            CREATE TABLE IF NOT EXISTS podcast_jobs (
                id VARCHAR(36) PRIMARY KEY,
                title VARCHAR(500) NOT NULL COMMENT '任务标题',
                type VARCHAR(50) NOT NULL COMMENT '播客类型',
                status VARCHAR(50) NOT NULL COMMENT '状态: 处理中, 已完成, 失败',
                progress INT DEFAULT 0 COMMENT '进度 0-100',
                language VARCHAR(20) DEFAULT 'chinese' COMMENT '语言',
                description TEXT COMMENT '描述',
                script_file VARCHAR(1000) COMMENT '脚本文件路径',
                audio_file VARCHAR(1000) COMMENT '音频文件路径',
                error_msg TEXT COMMENT '错误信息',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
                INDEX idx_status (status),
                INDEX idx_created_at (created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
            cursor.execute(create_table_query)
            conn.commit()
            cursor.close()
            
        except Error as e:
            print(f"创建任务表时出错: {e}")
            # 不抛出异常，以免影响服务启动
    
    def create_job(self, job_id: str, topic: str, type: str, language: str = 'chinese', description: str = None) -> str:
        """
        创建新任务
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            title = f"{type}播客: {topic}"
            if len(title) > 500:
                title = title[:497] + "..."
                
            insert_query = """
            INSERT INTO podcast_jobs (id, title, type, status, progress, language, description, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
            """
            cursor.execute(insert_query, (job_id, title, type, "处理中", 0, language, description))
            conn.commit()
            cursor.close()
            
            print(f"✅ [JobManager] 任务创建成功，ID: {job_id}")
            return job_id
            
        except Error as e:
            print(f"❌ [JobManager] 创建任务失败: {e}")
            raise
            
    def update_job_status(self, job_id: str, status: str, progress: int, error: str = None):
        """更新任务状态和进度"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            update_query = """
            UPDATE podcast_jobs 
            SET status = %s, progress = %s, error_msg = %s
            WHERE id = %s
            """
            cursor.execute(update_query, (status, progress, error, job_id))
            conn.commit()
            cursor.close()
            
        except Error as e:
            print(f"❌ [JobManager] 更新任务状态失败: {e}")

    def update_job_files(self, job_id: str, script_file: str = None, audio_file: str = None):
        """更新任务产生的文件路径"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            updates = []
            params = []
            
            if script_file is not None:
                updates.append("script_file = %s")
                params.append(script_file)
            
            if audio_file is not None:
                updates.append("audio_file = %s")
                params.append(audio_file)
                
            if not updates:
                return
                
            params.append(job_id)
            
            update_query = f"UPDATE podcast_jobs SET {', '.join(updates)} WHERE id = %s"
            cursor.execute(update_query, params)
            conn.commit()
            cursor.close()
            
        except Error as e:
            print(f"❌ [JobManager] 更新任务文件失败: {e}")

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """获取任务详情"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor(dictionary=True)
            
            query = "SELECT * FROM podcast_jobs WHERE id = %s"
            cursor.execute(query, (job_id,))
            row = cursor.fetchone()
            cursor.close()
            
            if not row:
                return None
                
            # 转换时间格式
            if row['created_at']:
                row['created_at'] = row['created_at'].isoformat()
            if row['updated_at']:
                row['updated_at'] = row['updated_at'].isoformat()
                
            # 兼容旧API字段名
            row['error'] = row['error_msg']
            
            return row
            
        except Error as e:
            print(f"❌ [JobManager] 获取任务详情失败: {e}")
            return None

    def get_all_jobs(self, limit: int = 50) -> List[Dict[str, Any]]:
        """获取所有任务列表"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor(dictionary=True)
            
            query = """
            SELECT * FROM podcast_jobs 
            ORDER BY created_at DESC 
            LIMIT %s
            """
            cursor.execute(query, (limit,))
            rows = cursor.fetchall()
            cursor.close()
            
            results = []
            for row in rows:
                if row['created_at']:
                    row['created_at'] = row['created_at'].isoformat()
                if row['updated_at']:
                    row['updated_at'] = row['updated_at'].isoformat()
                row['error'] = row['error_msg']
                results.append(row)
                
            return results
            
        except Error as e:
            print(f"❌ [JobManager] 获取任务列表失败: {e}")
            return []

    def close(self):
        """关闭数据库连接"""
        if self.connection and self.connection.is_connected():
            self.connection.close()

    def delete_job(self, job_id: str) -> bool:
        """删除任务"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            delete_query = "DELETE FROM podcast_jobs WHERE id = %s"
            cursor.execute(delete_query, (job_id,))
            conn.commit()
            success = cursor.rowcount > 0
            cursor.close()
            return success
        except Error as e:
            print(f"❌ [JobManager] 删除任务失败: {e}")
            return False

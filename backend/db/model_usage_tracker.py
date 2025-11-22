"""
MySQL记录模块，用于跟踪大模型的使用情况
"""
import os
import time
import json
from datetime import datetime
from typing import Dict, Any, Optional
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class ModelUsageTracker:
    """模型使用情况跟踪器"""
    
    def __init__(self):
        """初始化数据库连接"""
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'user': os.getenv('DB_USER', 'root'),
            'password': os.getenv('DB_PASSWORD', ''),
            'database': os.getenv('DB_NAME', 'usage_information'),  # 使用usage_information数据库
            'port': int(os.getenv('DB_PORT', '3306'))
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
            self.connection = mysql.connector.connect(**config)
            cursor = self.connection.cursor()
            
            # 创建数据库
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database}")
            self.connection.commit()
            
            # 关闭连接并重新连接到指定数据库
            cursor.close()
            self.connection.close()
            
            # 重新连接到指定数据库
            self.connection = mysql.connector.connect(**self.db_config)
            
        except Error as e:
            print(f"创建数据库时出错: {e}")
            raise
    
    def _create_table_if_not_exists(self):
        """如果表不存在，则创建表"""
        try:
            if not self.connection or not self.connection.is_connected():
                self.connection = mysql.connector.connect(**self.db_config)
                
            cursor = self.connection.cursor()
            
            # 创建模型使用记录表
            create_table_query = """
            CREATE TABLE IF NOT EXISTS model_usage_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                model_name VARCHAR(100) NOT NULL,
                request_time DATETIME NOT NULL,
                response_time DATETIME NOT NULL,
                duration_s INT NOT NULL,
                prompt_tokens INT NOT NULL,
                completion_tokens INT NOT NULL,
                total_tokens INT NOT NULL,
                user_input TEXT,
                model_response TEXT,
                function_call TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
            cursor.execute(create_table_query)
            self.connection.commit()
            cursor.close()
            
        except Error as e:
            print(f"创建表时出错: {e}")
            raise
    
    def log_model_usage(self, 
                       model_name: str, 
                       start_time: datetime, 
                       end_time: datetime,
                       usage_metadata: Dict[str, Any],
                       user_input: str,
                       model_response: str,
                       function_call: str):
        """
        记录模型使用情况
        
        Args:
            model_name: 模型名称
            start_time: 请求开始时间
            end_time: 请求结束时间
            usage_metadata: 使用元数据，包含token计数等信息
            user_input: 用户输入
            model_response: 模型响应
            function_call: 函数调用信息（如果有）
        """
        try:
            print(f"🔵 [ModelUsageTracker] 开始记录: model={model_name}, duration={(end_time - start_time).total_seconds()}s")
            print(f"🔵 [ModelUsageTracker] 数据库配置: {self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}")
            
            if not self.connection or not self.connection.is_connected():
                self.connection = mysql.connector.connect(**self.db_config)
                print(f"🔵 [ModelUsageTracker] 重新连接数据库")
                
            cursor = self.connection.cursor()
            
            # 计算持续时间（秒）
            duration_s = int((end_time - start_time).total_seconds())
            
            # 插入记录
            insert_query = """
            INSERT INTO model_usage_logs (
                model_name, request_time, response_time, duration_s,
                prompt_tokens, completion_tokens, total_tokens,
                user_input, model_response, function_call
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            cursor.execute(insert_query, (
                model_name,
                start_time,
                end_time,
                duration_s,
                usage_metadata.get('prompt_tokens', 0),
                usage_metadata.get('completion_tokens', 0),
                usage_metadata.get('total_tokens', 0),
                user_input,
                model_response,
                function_call
            ))
            
            self.connection.commit()
            affected_rows = cursor.rowcount
            cursor.close()
            print(f"✅ [ModelUsageTracker] 记录成功，影响行数: {affected_rows}")
            
        except Error as e:
            print(f"❌ [ModelUsageTracker] 记录模型使用情况时出错: {e}")
            import traceback
            traceback.print_exc()
            # 不抛出异常，避免影响主要功能
    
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

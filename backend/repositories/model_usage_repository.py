"""
模型使用跟踪仓储模块,用于跟踪大模型的使用情况
"""
from datetime import datetime
from typing import Dict, Any
from asyncmy.errors import Error
from asyncmy.cursors import DictCursor
from backend.repositories.base_repository import BaseRepository


class ModelUsageRepository(BaseRepository):
    """模型使用情况跟踪仓储"""
    
    def __init__(self):
        """初始化模型使用跟踪仓储"""
        super().__init__()
        # 表创建移至 _create_table_if_not_exists，由基类按需调用
    
    async def _create_table_if_not_exists(self):
        """如果表不存在,则创建表"""
        try:
            pool = await self.db_provider.get_pool()
            async with pool.acquire() as conn:
                async with conn.cursor(cursor=DictCursor) as cursor:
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
                    await cursor.execute(create_table_query)
                
                await conn.commit()
            
        except Error as e:
            print(f"创建表时出错: {e}")
            raise
    
    async def log_model_usage(self, 
                       model_name: str, 
                       start_time: datetime, 
                       end_time: datetime,
                       usage_metadata: Dict[str, Any],
                       user_input: str,
                       model_response: str,
                       function_call: str):
        """记录模型使用情况"""
        try:
            print(f"🔵 [ModelUsageRepository] 开始记录: model={model_name}, duration={(end_time - start_time).total_seconds()}s")
            
            async with (await self._get_connection()) as conn:
                async with conn.cursor(cursor=DictCursor) as cursor:
                    # 计算持续时间(秒)
                    duration_s = int((end_time - start_time).total_seconds())
                    
                    # 插入记录
                    insert_query = """
                    INSERT INTO model_usage_logs (
                        model_name, request_time, response_time, duration_s,
                        prompt_tokens, completion_tokens, total_tokens,
                        user_input, model_response, function_call
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    
                    await cursor.execute(insert_query, (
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
                    
                    affected_rows = cursor.rowcount
                    print(f"✅ [ModelUsageRepository] 记录成功,影响行数: {affected_rows}")
                
                await conn.commit()
            
        except Error as e:
            print(f"❌ [ModelUsageRepository] 记录模型使用情况时出错: {e}")
            import traceback
            traceback.print_exc()
            # 不抛出异常,避免影响主要功能



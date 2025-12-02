"""
基础仓储模块
提供数据库连接管理和基础仓储类
"""
import asyncio
import asyncmy
from asyncmy.cursors import DictCursor
from asyncmy.errors import Error
from typing import Optional, AsyncGenerator
from backend.core.config import get_db_config_dict


class DbConnectionProvider:
    """数据库连接提供者,统一管理数据库连接"""
    
    def __init__(self):
        """初始化数据库连接提供者"""
        self.db_config = get_db_config_dict()
        # 适配 asyncmy 参数: connection_timeout -> connect_timeout
        if 'connection_timeout' in self.db_config:
            self.db_config['connect_timeout'] = self.db_config.pop('connection_timeout')
        
        self.pool: Optional[asyncmy.Pool] = None
    
    async def get_pool(self) -> asyncmy.Pool:
        """
        获取数据库连接池
        
        Returns:
            asyncmy.Pool: 数据库连接池
        """
        if not self.pool:
            try:
                self.pool = await asyncmy.create_pool(**self.db_config)
            except Error as e:
                print(f"创建数据库连接池错误: {e}")
                raise
        return self.pool

    async def close(self):
        """关闭数据库连接池"""
        if self.pool:
            self.pool.close()
            await self.pool.wait_closed()
            self.pool = None
    
    async def __aenter__(self):
        """支持异步上下文管理器"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """退出上下文时关闭连接"""
        await self.close()


class BaseRepository:
    """
    基础仓储类,所有仓储类的基类
    提供通用的数据库操作方法
    """
    
    def __init__(self):
        """初始化基础仓储"""
        self.db_provider = DbConnectionProvider()
        self.db_config = get_db_config_dict()
        self._initialized = False
        
    async def _ensure_initialized(self):
        """确保数据库和表已初始化"""
        if not self._initialized:
            await self._ensure_database_exists()
            await self._create_table_if_not_exists()
            self._initialized = True

    async def _ensure_database_exists(self):
        """确保数据库存在,如果不存在则创建"""
        try:
            # 连接到MySQL服务器(不指定数据库)
            config = self.db_config.copy()
            database = config.pop('database')
            if 'connection_timeout' in config:
                config['connect_timeout'] = config.pop('connection_timeout')
            
            conn = await asyncmy.connect(**config)
            async with conn.cursor() as cursor:
                await cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database}")
            
            await conn.ensure_closed()
            
        except Error as e:
            print(f"创建数据库时出错: {e}")
            # 不抛出异常,允许使用已存在的数据库

    async def _create_table_if_not_exists(self):
        """
        子类应实现此方法以创建表
        """
        pass

    async def _get_connection(self):
        """
        获取数据库连接上下文管理器
        
        Usage:
            async with (await self._get_connection()) as conn:
                async with conn.cursor() as cursor:
                    ...
        """
        await self._ensure_initialized()
        pool = await self.db_provider.get_pool()
        return pool.acquire()
    
    async def close(self):
        """关闭数据库连接"""
        await self.db_provider.close()

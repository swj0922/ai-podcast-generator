"""
基础仓储模块
提供数据库连接管理和基础仓储类
"""
import mysql.connector
from mysql.connector import Error
from typing import Optional
from backend.core.config import get_db_config_dict


class DbConnectionProvider:
    """数据库连接提供者,统一管理数据库连接"""
    
    def __init__(self):
        """初始化数据库连接提供者"""
        self.db_config = get_db_config_dict()
        self.connection: Optional[mysql.connector.MySQLConnection] = None
    
    def get_connection(self) -> mysql.connector.MySQLConnection:
        """
        获取数据库连接,如果连接不存在或已断开则重新连接
        
        Returns:
            mysql.connector.MySQLConnection: 数据库连接对象
        """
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


class BaseRepository:
    """
    基础仓储类,所有仓储类的基类
    提供通用的数据库操作方法
    """
    
    def __init__(self):
        """初始化基础仓储"""
        self.db_provider = DbConnectionProvider()
        self.db_config = get_db_config_dict()
        self._ensure_database_exists()
    
    def _ensure_database_exists(self):
        """确保数据库存在,如果不存在则创建"""
        try:
            # 连接到MySQL服务器(不指定数据库)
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
            # 不抛出异常,允许使用已存在的数据库
    
    def _get_connection(self) -> mysql.connector.MySQLConnection:
        """
        获取数据库连接
        
        Returns:
            mysql.connector.MySQLConnection: 数据库连接对象
        """
        return self.db_provider.get_connection()
    
    def close(self):
        """关闭数据库连接"""
        self.db_provider.close()
    
    def __enter__(self):
        """支持上下文管理器"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文时关闭连接"""
        self.close()

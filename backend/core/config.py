"""
统一配置管理模块
提供数据库配置的集中管理,避免各模块重复读取环境变量
"""
import os
from typing import Dict, Any
from dataclasses import dataclass
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


@dataclass
class DatabaseConfig:
    """数据库配置数据类"""
    host: str
    port: int
    user: str
    password: str
    database: str
    connection_timeout: int = 5
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式,用于 mysql.connector.connect()"""
        return {
            'host': self.host,
            'port': self.port,
            'user': self.user,
            'password': self.password,
            'database': self.database,
            'connection_timeout': self.connection_timeout
        }


def get_db_config() -> DatabaseConfig:
    """
    从环境变量获取数据库配置
    
    Returns:
        DatabaseConfig: 数据库配置对象
    """
    return DatabaseConfig(
        host=os.getenv('DB_HOST', 'localhost'),
        port=int(os.getenv('DB_PORT', '3306')),
        user=os.getenv('DB_USER', 'root'),
        password=os.getenv('DB_PASSWORD', ''),
        database=os.getenv('DB_NAME', 'usage_information'),
        connection_timeout=int(os.getenv('DB_CONNECT_TIMEOUT', '5'))
    )


def get_db_config_dict() -> Dict[str, Any]:
    """
    获取数据库配置的字典格式
    
    Returns:
        Dict[str, Any]: 数据库配置字典
    """
    return get_db_config().to_dict()

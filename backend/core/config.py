"""
统一配置管理模块
提供数据库配置的集中管理,避免各模块重复读取环境变量
"""
import os
import sys
from typing import Dict, Any
from dataclasses import dataclass

# 导入settings_manager
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.core.settings_manager import settings_manager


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
    从settings_manager获取数据库配置
    
    Returns:
        DatabaseConfig: 数据库配置对象
    """
    db_settings = settings_manager.get_database_settings()
    
    return DatabaseConfig(
        host=db_settings.get('host', 'localhost'),
        port=int(db_settings.get('port', '3306')),
        user=db_settings.get('user', 'root'),
        password=db_settings.get('password', ''),
        database=db_settings.get('database', 'usage_information'),
        connection_timeout=int(db_settings.get('connection_timeout', '5'))
    )


def get_db_config_dict() -> Dict[str, Any]:
    """
    获取数据库配置的字典格式
    
    Returns:
        Dict[str, Any]: 数据库配置字典
    """
    return get_db_config().to_dict()
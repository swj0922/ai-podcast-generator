#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
向量数据库管理器
使用ChromaDB存储和检索播客文本，支持相似度检测
"""

import os
import chromadb
from chromadb.config import Settings
from typing import List, Dict, Tuple, Optional
from datetime import datetime


class VectorStoreManager:
    """向量数据库管理器"""
    
    def __init__(self, persist_directory: str = None):
        """
        初始化向量数据库管理器
        
        Args:
            persist_directory: 持久化目录路径，如果为None则使用默认路径
        """
        # 设置持久化目录
        if persist_directory is None:
            persist_directory = os.path.join("data", "chroma_db")
        
        self.persist_directory = persist_directory
        
        # 确保目录存在
        os.makedirs(persist_directory, exist_ok=True)
        
        # 初始化ChromaDB客户端
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # 获取或创建播客集合
        self._collection = None
        self._ensure_collection()
        
        print(f"向量数据库已初始化，持久化目录：{persist_directory}")
    
    def _ensure_collection(self):
        """确保collection存在"""
        try:
            if self._collection is None:
                self._collection = self.client.get_or_create_collection(
                    name="podcast_scripts",
                    metadata={"description": "播客脚本向量存储"}
                )
        except Exception as e:
            print(f"获取或创建集合失败，尝试重新创建: {e}")
            try:
                # 尝试直接创建
                self._collection = self.client.create_collection(
                    name="podcast_scripts",
                    metadata={"description": "播客脚本向量存储"}
                )
            except Exception as e2:
                print(f"创建集合失败，尝试获取现有集合: {e2}")
                try:
                    self._collection = self.client.get_collection(name="podcast_scripts")
                except Exception as e3:
                    print(f"获取现有集合也失败: {e3}")
                    raise
    
    @property
    def collection(self):
        """获取collection，确保存在"""
        if self._collection is None:
            self._ensure_collection()
        return self._collection
    
    def add_podcast_script(
        self, 
        script_text: str, 
        podcast_type: str, 
        topic: str = "",
        script_path: str = "",
        timestamp: str = None
    ) -> str:
        """
        添加播客脚本到向量数据库
        
        Args:
            script_text: 播客脚本文本
            podcast_type: 播客类型（jokes, bedtime, science等）
            topic: 播客主题
            script_path: 脚本文件路径
            timestamp: 时间戳
        
        Returns:
            文档ID
        """
        try:
            # 确保collection存在
            if self._collection is None:
                self._ensure_collection()
            
            # 生成唯一ID
            if timestamp is None:
                timestamp = datetime.now().isoformat()
            
            doc_id = f"{podcast_type}_{timestamp.replace(':', '-').replace('.', '-')}"
            
            # 准备元数据
            metadata = {
                "type": podcast_type,
                "topic": topic,
                "script_path": script_path,
                "timestamp": timestamp,
                "length": len(script_text)
            }
            
            # 添加到集合
            self.collection.add(
                documents=[script_text],
                metadatas=[metadata],
                ids=[doc_id]
            )
            
            print(f"已添加播客脚本到向量数据库，ID: {doc_id}, 类型: {podcast_type}")
            return doc_id
            
        except Exception as e:
            print(f"⚠️ 添加脚本失败: {e}")
            # 尝试重新初始化collection
            try:
                print("尝试重新初始化collection...")
                self._collection = None
                self._ensure_collection()
                # 重试添加
                if timestamp is None:
                    timestamp = datetime.now().isoformat()
                doc_id = f"{podcast_type}_{timestamp.replace(':', '-').replace('.', '-')}"
                metadata = {
                    "type": podcast_type,
                    "topic": topic,
                    "script_path": script_path,
                    "timestamp": timestamp,
                    "length": len(script_text)
                }
                self.collection.add(
                    documents=[script_text],
                    metadatas=[metadata],
                    ids=[doc_id]
                )
                print(f"✅ 重试成功，已添加脚本，ID: {doc_id}")
                return doc_id
            except Exception as retry_error:
                print(f"❌ 重试添加脚本也失败: {retry_error}")
                import traceback
                traceback.print_exc()
                raise
    
    def search_similar_scripts(
        self, 
        script_text: str, 
        podcast_type: str, 
        similarity_threshold: float = 0.8,
        top_k: int = 10
    ) -> List[Dict]:
        """
        搜索相似的播客脚本
        
        Args:
            script_text: 要搜索的脚本文本
            podcast_type: 播客类型，仅在相同类型中搜索
            similarity_threshold: 相似度阈值（0-1），默认0.8
            top_k: 返回前k个结果
        
        Returns:
            相似脚本列表，每个元素包含：
            - id: 文档ID
            - text: 脚本文本
            - metadata: 元数据
            - similarity: 相似度分数（0-1，1表示完全相同）
        """
        try:
            # 确保collection存在
            if self._collection is None:
                self._ensure_collection()
            
            # 查询向量数据库，只在相同类型的文档中搜索
            results = self.collection.query(
                query_texts=[script_text],
                n_results=top_k,
                where={"type": podcast_type}  # 仅搜索相同类型的播客
            )
            
            # 处理结果
            similar_scripts = []
            
            if results['ids'] and len(results['ids'][0]) > 0:
                ids = results['ids'][0]
                documents = results['documents'][0]
                metadatas = results['metadatas'][0]
                distances = results['distances'][0]
                
                for i in range(len(ids)):
                    # ChromaDB返回的是距离（越小越相似），转换为相似度分数（0-1）
                    # 使用余弦相似度：similarity = 1 - (distance / 2)
                    # 距离范围是[0, 2]，距离0表示完全相同，距离2表示完全相反
                    similarity = 1.0 - (distances[i] / 2.0)
                    
                    # 只返回相似度高于阈值的结果
                    if similarity >= similarity_threshold:
                        similar_scripts.append({
                            "id": ids[i],
                            "text": documents[i],
                            "metadata": metadatas[i],
                            "similarity": similarity
                        })
            
            # 按相似度降序排序
            similar_scripts.sort(key=lambda x: x['similarity'], reverse=True)
            
            print(f"找到 {len(similar_scripts)} 个相似度 >= {similarity_threshold} 的播客脚本")
            return similar_scripts
            
        except Exception as e:
            print(f"⚠️ 搜索相似脚本失败: {e}")
            # 尝试重新初始化collection
            try:
                print("尝试重新初始化collection...")
                self._collection = None
                self._ensure_collection()
                # 重试一次
                results = self.collection.query(
                    query_texts=[script_text],
                    n_results=top_k,
                    where={"type": podcast_type}
                )
                # 处理结果
                similar_scripts = []
                if results['ids'] and len(results['ids'][0]) > 0:
                    ids = results['ids'][0]
                    documents = results['documents'][0]
                    metadatas = results['metadatas'][0]
                    distances = results['distances'][0]
                    for i in range(len(ids)):
                        similarity = 1.0 - (distances[i] / 2.0)
                        if similarity >= similarity_threshold:
                            similar_scripts.append({
                                "id": ids[i],
                                "text": documents[i],
                                "metadata": metadatas[i],
                                "similarity": similarity
                            })
                similar_scripts.sort(key=lambda x: x['similarity'], reverse=True)
                print(f"✅ 重试成功，找到 {len(similar_scripts)} 个相似脚本")
                return similar_scripts
            except Exception as retry_error:
                print(f"❌ 重试也失败: {retry_error}")
                import traceback
                traceback.print_exc()
                return []
    
    def get_script_by_id(self, doc_id: str) -> Optional[Dict]:
        """
        根据ID获取脚本
        
        Args:
            doc_id: 文档ID
        
        Returns:
            脚本信息，如果不存在则返回None
        """
        try:
            result = self.collection.get(
                ids=[doc_id]
            )
            
            if result['ids'] and len(result['ids']) > 0:
                return {
                    "id": result['ids'][0],
                    "text": result['documents'][0],
                    "metadata": result['metadatas'][0]
                }
            return None
        except Exception as e:
            print(f"获取脚本失败: {e}")
            return None
    
    def delete_script(self, doc_id: str) -> bool:
        """
        删除脚本
        
        Args:
            doc_id: 文档ID
        
        Returns:
            是否删除成功
        """
        try:
            self.collection.delete(ids=[doc_id])
            print(f"已删除脚本: {doc_id}")
            return True
        except Exception as e:
            print(f"删除脚本失败: {e}")
            return False
    
    def get_all_scripts_by_type(self, podcast_type: str) -> List[Dict]:
        """
        获取指定类型的所有脚本
        
        Args:
            podcast_type: 播客类型
        
        Returns:
            脚本列表
        """
        try:
            # ChromaDB的get方法支持where条件
            results = self.collection.get(
                where={"type": podcast_type}
            )
            
            scripts = []
            if results['ids'] and len(results['ids']) > 0:
                for i in range(len(results['ids'])):
                    scripts.append({
                        "id": results['ids'][i],
                        "text": results['documents'][i],
                        "metadata": results['metadatas'][i]
                    })
            
            print(f"找到 {len(scripts)} 个 {podcast_type} 类型的脚本")
            return scripts
        except Exception as e:
            print(f"获取脚本列表失败: {e}")
            return []
    
    def clear_all(self):
        """清除所有数据（慎用）"""
        try:
            # 删除并重新创建集合
            self.client.delete_collection("podcast_scripts")
            self._collection = None
            self._ensure_collection()
            print("已清除所有向量数据")
        except Exception as e:
            print(f"清除数据失败: {e}")


# 全局单例（延迟初始化）
_vector_store_manager_instance = None

def _get_vector_store_manager():
    """获取向量数据库管理器单例（延迟初始化）"""
    global _vector_store_manager_instance
    if _vector_store_manager_instance is None:
        try:
            print("正在初始化向量数据库管理器...")
            _vector_store_manager_instance = VectorStoreManager()
        except Exception as e:
            print(f"❌ 初始化向量数据库失败: {e}")
            import traceback
            traceback.print_exc()
            raise
    return _vector_store_manager_instance

# 代理类，实现延迟初始化
class VectorStoreManagerProxy:
    """代理类，实现延迟初始化"""
    def __getattr__(self, name):
        manager = _get_vector_store_manager()
        return getattr(manager, name)
    
    def __repr__(self):
        return f"<VectorStoreManagerProxy>"

# 创建全局单例代理
vector_store_manager = VectorStoreManagerProxy()


def test_vector_store_connection():
    """测试向量数据库连接"""
    try:
        manager = _get_vector_store_manager()
        # 尝试添加一个测试文档
        test_id = manager.add_podcast_script(
            script_text="测试文本",
            podcast_type="test",
            topic="连接测试"
        )
        # 立即删除
        manager.delete_script(test_id)
        print("✅ 向量数据库连接测试成功")
        return True
    except Exception as e:
        print(f"❌ 向量数据库连接测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    # 测试代码
    manager = VectorStoreManager()
    
    # 添加测试数据
    script1 = "今天我们来讲一个关于小兔子的睡前故事。从前有一只可爱的小兔子，它住在美丽的森林里..."
    doc_id1 = manager.add_podcast_script(
        script_text=script1,
        podcast_type="bedtime",
        topic="小兔子的故事"
    )
    
    script2 = "大家好，今天给大家讲个笑话。有一天小明去买水果..."
    doc_id2 = manager.add_podcast_script(
        script_text=script2,
        podcast_type="jokes",
        topic="买水果"
    )
    
    # 测试搜索相似脚本
    query_text = "今天我们来讲一个关于小兔子的故事。很久很久以前，有一只小兔子住在森林里..."
    similar = manager.search_similar_scripts(
        script_text=query_text,
        podcast_type="bedtime",
        similarity_threshold=0.7
    )
    
    print(f"\n相似搜索结果：")
    for item in similar:
        print(f"- 相似度: {item['similarity']:.3f}, 主题: {item['metadata']['topic']}")
        print(f"  文本片段: {item['text'][:50]}...")


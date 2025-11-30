#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
相似度检测辅助模块
用于在播客生成后检测与历史内容的相似度
"""

from typing import Dict, List, Optional
from backend.repositories.vector_store_manager import vector_store_manager


def check_similarity(
    script_text: str,
    podcast_type: str,
    similarity_threshold: float = 0.8
) -> Dict:
    """
    检测脚本与历史内容的相似度
    
    Args:
        script_text: 生成的脚本文本
        podcast_type: 播客类型
        similarity_threshold: 相似度阈值
    
    Returns:
        包含相似度检测结果的字典：
        - has_similar: 是否存在相似内容
        - similar_count: 相似内容数量
        - most_similar: 最相似的内容
        - similar_scripts: 所有相似内容列表
    """
    try:
        # 搜索相似脚本
        similar_scripts = vector_store_manager.search_similar_scripts(
            script_text=script_text,
            podcast_type=podcast_type,
            similarity_threshold=similarity_threshold,
            top_k=5
        )
        
        has_similar = len(similar_scripts) > 0
        similar_count = len(similar_scripts)
        most_similar = similar_scripts[0] if similar_scripts else None
        
        return {
            "has_similar": has_similar,
            "similar_count": similar_count,
            "most_similar": most_similar,
            "similar_scripts": similar_scripts
        }
    except Exception as e:
        # 如果检测失败，返回空结果，不影响主流程
        print(f"⚠️ 相似度检测失败，继续正常流程: {e}")
        import traceback
        traceback.print_exc()
        return {
            "has_similar": False,
            "similar_count": 0,
            "most_similar": None,
            "similar_scripts": []
        }


def create_anti_repetition_prompt(
    original_prompt: str,
    similar_scripts: List[Dict],
    max_examples: int = 3
) -> str:
    """
    创建避免重复的提示词
    
    Args:
        original_prompt: 原始提示词
        similar_scripts: 相似脚本列表
        max_examples: 最多包含的相似脚本数量
    
    Returns:
        增强后的提示词
    """
    if not similar_scripts:
        return original_prompt
    
    # 限制相似脚本数量
    examples = similar_scripts[:max_examples]
    
    # 构建避免重复的提示
    anti_repetition_text = "\n\n【重要提示】以下是已经存在的类似内容，请务必避免重复这些内容的主题、情节或创意：\n\n"
    
    for i, script in enumerate(examples, 1):
        topic = script['metadata'].get('topic', '未知主题')
        similarity = script['similarity']
        text_preview = script['text'][:200] + "..." if len(script['text']) > 200 else script['text']
        
        anti_repetition_text += f"【已有内容{i}】（相似度：{similarity:.2%}）\n"
        anti_repetition_text += f"主题：{topic}\n"
        anti_repetition_text += f"内容预览：{text_preview}\n\n"
    
    anti_repetition_text += "请生成完全不同的内容，避免重复上述主题、情节、角色或创意。要求内容新颖、独特、富有创意。\n"
    anti_repetition_text += "=" * 50 + "\n\n"
    
    # 将避免重复的提示添加到原始提示词前面
    enhanced_prompt = anti_repetition_text + original_prompt
    
    return enhanced_prompt


def store_script_to_vector_db(
    script_text: str,
    podcast_type: str,
    topic: str = "",
    script_path: str = ""
) -> str:
    """
    将脚本存储到向量数据库
    
    Args:
        script_text: 脚本文本
        podcast_type: 播客类型
        topic: 主题
        script_path: 脚本路径
    
    Returns:
        文档ID，如果失败则返回空字符串
    """
    try:
        return vector_store_manager.add_podcast_script(
            script_text=script_text,
            podcast_type=podcast_type,
            topic=topic,
            script_path=script_path
        )
    except Exception as e:
        print(f"⚠️ 存储到向量数据库失败，但不影响主流程: {e}")
        import traceback
        traceback.print_exc()
        return ""

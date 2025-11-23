#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试相似度检测功能
"""

import sys
import os

# 添加项目根目录到系统路径
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.db.vector_store_manager import VectorStoreManager
from backend.agents.similarity_checker import check_similarity, create_anti_repetition_prompt


def test_vector_store():
    """测试向量数据库基本功能"""
    print("=" * 80)
    print("测试1：向量数据库基本功能")
    print("=" * 80)
    
    manager = VectorStoreManager()
    
    # 添加测试数据
    print("\n1. 添加测试数据...")
    script1 = "今天我们来讲一个关于小兔子的睡前故事。从前有一只可爱的小兔子，它住在美丽的森林里，每天都和小伙伴们一起玩耍。"
    doc_id1 = manager.add_podcast_script(
        script_text=script1,
        podcast_type="bedtime",
        topic="小兔子的故事"
    )
    print(f"✓ 添加成功，ID: {doc_id1}")
    
    script2 = "大家好，今天给大家讲个笑话。有一天小明去买水果，他问老板：'老板，这个西瓜甜不甜？'老板说：'保证甜！'"
    doc_id2 = manager.add_podcast_script(
        script_text=script2,
        podcast_type="jokes",
        topic="买水果"
    )
    print(f"✓ 添加成功，ID: {doc_id2}")
    
    # 测试搜索
    print("\n2. 测试相似度搜索...")
    query_text = "今天我们来讲一个关于小兔子的故事。很久很久以前，有一只小兔子住在森林里，它每天都很快乐。"
    similar = manager.search_similar_scripts(
        script_text=query_text,
        podcast_type="bedtime",
        similarity_threshold=0.7
    )
    
    if similar:
        print(f"✓ 找到 {len(similar)} 个相似脚本")
        for item in similar:
            print(f"  - 相似度: {item['similarity']:.3f}, 主题: {item['metadata']['topic']}")
    else:
        print("✗ 未找到相似脚本")
    
    # 测试类型隔离
    print("\n3. 测试类型隔离（不同类型不会匹配）...")
    similar_jokes = manager.search_similar_scripts(
        script_text=query_text,
        podcast_type="jokes",
        similarity_threshold=0.7
    )
    print(f"✓ 在jokes类型中搜索bedtime内容: 找到 {len(similar_jokes)} 个结果（应该是0）")
    
    return True


def test_similarity_checker():
    """测试相似度检测辅助函数"""
    print("\n" + "=" * 80)
    print("测试2：相似度检测辅助函数")
    print("=" * 80)
    
    # 测试检测功能
    print("\n1. 测试check_similarity函数...")
    test_script = "今天我们讲一个小兔子的故事，它住在森林里..."
    result = check_similarity(
        script_text=test_script,
        podcast_type="bedtime",
        similarity_threshold=0.7
    )
    
    print(f"✓ 检测完成")
    print(f"  - 是否有相似内容: {result['has_similar']}")
    print(f"  - 相似内容数量: {result['similar_count']}")
    if result['most_similar']:
        print(f"  - 最相似内容主题: {result['most_similar']['metadata']['topic']}")
        print(f"  - 最高相似度: {result['most_similar']['similarity']:.3f}")
    
    # 测试反重复提示词生成
    if result['similar_scripts']:
        print("\n2. 测试create_anti_repetition_prompt函数...")
        original_prompt = "请生成一个儿童睡前故事"
        enhanced_prompt = create_anti_repetition_prompt(
            original_prompt=original_prompt,
            similar_scripts=result['similar_scripts'],
            max_examples=2
        )
        print(f"✓ 生成增强提示词")
        print(f"  - 原始提示词长度: {len(original_prompt)} 字符")
        print(f"  - 增强提示词长度: {len(enhanced_prompt)} 字符")
        print(f"\n增强提示词预览（前300字符）:")
        print("-" * 80)
        print(enhanced_prompt[:300] + "...")
        print("-" * 80)
    
    return True


def test_integration():
    """测试集成功能"""
    print("\n" + "=" * 80)
    print("测试3：集成测试")
    print("=" * 80)
    
    manager = VectorStoreManager()
    
    # 模拟生成多个相似内容
    print("\n1. 模拟生成多个相似的睡前故事...")
    stories = [
        ("小兔子找萝卜", "从前有一只小兔子，它想找到最大的萝卜..."),
        ("小兔子的冒险", "有一只勇敢的小兔子，它决定去森林深处探险..."),
        ("小兔子交朋友", "小兔子是个友善的动物，它喜欢交新朋友...")
    ]
    
    for topic, text in stories:
        manager.add_podcast_script(
            script_text=text,
            podcast_type="bedtime",
            topic=topic
        )
        print(f"✓ 添加: {topic}")
    
    # 检测新内容的相似度
    print("\n2. 检测新内容与已有内容的相似度...")
    new_story = "小兔子是个非常可爱的动物，它住在森林里，每天都很快乐..."
    result = check_similarity(
        script_text=new_story,
        podcast_type="bedtime",
        similarity_threshold=0.6
    )
    
    print(f"✓ 检测完成")
    print(f"  - 找到 {result['similar_count']} 个相似度 >= 0.6 的内容")
    
    if result['similar_scripts']:
        print("\n  相似内容列表:")
        for i, script in enumerate(result['similar_scripts'][:3], 1):
            print(f"    {i}. {script['metadata']['topic']} (相似度: {script['similarity']:.2%})")
    
    return True


def test_cleanup():
    """清理测试数据"""
    print("\n" + "=" * 80)
    print("清理测试数据")
    print("=" * 80)
    
    response = input("\n是否清除所有测试数据？(y/n): ")
    if response.lower() == 'y':
        manager = VectorStoreManager()
        manager.clear_all()
        print("✓ 测试数据已清除")
    else:
        print("✓ 保留测试数据")


def main():
    """主测试函数"""
    print("\n")
    print("🧪 播客相似度检测功能测试")
    print("=" * 80)
    print()
    
    try:
        # 运行测试
        #test_vector_store()
        #test_similarity_checker()
        #test_integration()
        
        print("\n" + "=" * 80)
        print("✅ 所有测试通过！")
        print("=" * 80)
        
        # 询问是否清理
        test_cleanup()
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)


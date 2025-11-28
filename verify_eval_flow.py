import os
import sys
from dotenv import load_dotenv

# 添加项目根目录到系统路径
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.core.eval_agent import NewsEvaluator

def test_evaluator():
    print("开始测试 NewsEvaluator...")
    
    # 模拟一个简短的、信息不全的新闻文章
    topic = "SpaceX Starship Launch"
    initial_article = """
    SpaceX launched its Starship rocket today. It was a test flight. The rocket lifted off from the launch pad and flew into the sky. Many people watched the event.
    """
    
    print(f"测试话题: {topic}")
    print(f"初始文章:\n{initial_article}")
    
    try:
        evaluator = NewsEvaluator(model_name="gemini-2.5-flash")
        
        # 运行优化循环
        refined_article = evaluator.run_refinement_loop(initial_article, topic, max_iterations=2)
        
        print("\n" + "="*50)
        print("最终优化后的文章:")
        print("="*50)
        print(refined_article)
        
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_evaluator()

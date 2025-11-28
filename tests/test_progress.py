import sys
import os
import time
from unittest.mock import MagicMock, patch

# Add project root to sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.apps.pipeline import PodcastPipeline

def mock_progress_callback(progress, message):
    print(f"[CALLBACK] Progress: {progress}, Message: {message}")

def test_pipeline_progress():
    print("Testing pipeline progress callback...")
    pipeline = PodcastPipeline()
    
    # Create a dummy search file
    dummy_search_file = "dummy_search.txt"
    with open(dummy_search_file, "w", encoding="utf-8") as f:
        f.write("Dummy news content for testing evaluation.")
        
    # Mock ArticleGenerator
    class MockArticleGenerator:
        def process_news_file(self, search_file, output_file):
            with open(output_file, "w", encoding="utf-8") as f:
                f.write("Generated article content based on dummy news.")
            return output_file

    pipeline.article_generator = MockArticleGenerator()
    
    # Mock NewsEvaluator
    class MockEvaluator:
        def __init__(self, model_name):
            pass
            
        def run_refinement_loop(self, article, topic, progress_callback=None):
            if progress_callback:
                progress_callback("Mock evaluation started")
                progress_callback("Mock evaluation loop 1")
            return article + " (refined)"

    # Patch NewsEvaluator where it is imported/used
    # Since pipeline.py imports it inside the method, we need to patch 'backend.core.eval_agent.NewsEvaluator'
    # This requires backend.core.eval_agent to be importable.
    
    try:
        with patch('backend.core.eval_agent.NewsEvaluator', side_effect=MockEvaluator):
            pipeline.step2_generate_article(dummy_search_file, topic="Test Topic", progress_callback=mock_progress_callback)
    except ImportError:
        # Fallback if import fails (e.g. if environment is weird), try patching sys.modules
        print("Standard patch failed, trying sys.modules patch...")
        mock_module = MagicMock()
        mock_module.NewsEvaluator = MockEvaluator
        with patch.dict('sys.modules', {'backend.core.eval_agent': mock_module}):
             pipeline.step2_generate_article(dummy_search_file, topic="Test Topic", progress_callback=mock_progress_callback)
    finally:
        if os.path.exists(dummy_search_file):
            os.remove(dummy_search_file)

if __name__ == "__main__":
    test_pipeline_progress()

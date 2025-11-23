import os
import time
from backend.db.model_manager import model_manager
from backend.db.vector_store_manager import vector_store_manager

class PodcastAgent:
    def __init__(self, model_name: str):
        self.model = model_manager.get_model(model_name)
        print(f"播客代理初始化，模型: {model_name}")

    def generate_broadcast(self, prompt: str, language: str, filename_prefix: str, topic: str = "", store_in_vector_db: bool = True):
        """
        生成播客脚本
        
        Args:
            prompt: 生成提示词
            language: 语言
            filename_prefix: 文件名前缀（用于标识播客类型）
            topic: 播客主题
            store_in_vector_db: 是否存储到向量数据库，默认True
        
        Returns:
            脚本文件路径
        """
        ts = time.strftime("%Y%m%d_%H%M%S")
        out_dir = os.path.join("data", "output", "text")
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, f"{ts}_{filename_prefix}_broadcast_script.txt")
        text = self.model.generate_content(prompt, temperature=0.7)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(text)
        
        # 存储到向量数据库
        if store_in_vector_db:
            try:
                vector_store_manager.add_podcast_script(
                    script_text=text,
                    podcast_type=filename_prefix,
                    topic=topic,
                    script_path=out_path,
                    timestamp=ts
                )
                print(f"已将播客脚本存储到向量数据库")
            except Exception as e:
                print(f"存储到向量数据库失败: {e}")
        
        return out_path

    def stream_broadcast_tokens(self, prompt: str):
        print(f"开始流式生成内容，提示: {prompt}")
        result = self.model.stream_generate_content(prompt, temperature=0.7)
        print(f"模型流式生成器: {result}")
        for tok in result:
            if tok:
                print(f"生成token: {repr(tok)}")
                yield tok
        print("流式生成完成")

def get_agent_and_voice(chosen_type: str, model_name: str, audience_age: int | None = None):
    if chosen_type == "jokes":
        from backend.agents.jokes_agent import JokesAgent
        return JokesAgent(model_name), "Cherry", "jokes"
    elif chosen_type == "bedtime":
        from backend.agents.bedtime_agent import BedtimeAgent
        return BedtimeAgent(model_name), "Cherry", "bedtime"
    else:
        from backend.agents.science_agent import ScienceAgent
        return ScienceAgent(model_name), "Ethan", "science"
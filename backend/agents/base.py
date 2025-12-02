import os
import time
from backend.models.model_manager import model_manager
from backend.repositories.vector_store_manager import vector_store_manager

class PodcastAgent:
    def __init__(self, model_name: str):
        self.model = model_manager.get_model(model_name)
        print(f"播客代理初始化，模型: {model_name}")

    async def stream_broadcast_tokens(self, prompt: str):
        print(f"开始流式生成内容，提示: {prompt}")
        result = self.model.stream_generate_content(prompt)
        print(f"模型流式生成器: {result}")
        async for tok in result:
            if tok:
                print(f"生成token: {repr(tok)}")
                yield tok
        print("流式生成完成")

def get_agent_and_voice(chosen_type: str, model_name: str):
    if chosen_type == "jokes":
        from backend.agents.jokes_agent import JokesAgent
        return JokesAgent(model_name), "Cherry", "jokes"
    elif chosen_type == "bedtime":
        from backend.agents.bedtime.agent import BedtimeAgent
        return BedtimeAgent(model_name), "Cherry", "bedtime"
    elif chosen_type == "news":
        from backend.agents.news.agent import NewsAgent
        return NewsAgent(model_name), "News", "news"
    else:
        from backend.agents.science_agent import ScienceAgent
        return ScienceAgent(model_name), "Ethan", "science"

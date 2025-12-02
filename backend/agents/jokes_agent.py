from backend.agents.base import PodcastAgent

class JokesAgent(PodcastAgent):
    async def run_streaming(self, topic: str, language: str):
        prompt = (
            f"语言: {language}\n"
            f"任务: 生成一段笑话，200字以内。\n"
            f"主题: {topic if topic else '不限'}\n"
        )
        print(f"笑话代理开始流式生成，提示: {prompt}")
        result = self.stream_broadcast_tokens(prompt)
        print(f"笑话代理流式生成结果: {result}")
        async for token in result:
            yield token
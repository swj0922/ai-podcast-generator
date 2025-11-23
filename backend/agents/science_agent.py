from backend.agents.base import PodcastAgent

class ScienceAgent(PodcastAgent):
    def run(self, topic: str, language: str):
        prompt = (
            f"语言: {language}\n"
            f"任务: 生成科普型播客独白，结构为引入-解释-类比例子-总结-一个小测问题，时长约3-5分钟。\n"
            f"主题: {topic if topic else '不限'}\n"
            f"要求: 单人旁白；内容准确易懂；避免不当信息。"
        )
        return self.generate_broadcast(prompt, language, "science", topic=topic)

    def run_streaming(self, topic: str, language: str):
        prompt = (
            f"语言: {language}\n"
            f"任务: 生成科普型播客独白，结构为引入-解释-类比例子-总结-一个小测问题，时长约3-5分钟。\n"
            f"主题: {topic if topic else '不限'}\n"
            f"要求: 单人旁白；内容准确易懂；避免不当信息。"
        )
        return self.stream_broadcast_tokens(prompt)
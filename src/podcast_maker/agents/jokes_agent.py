from podcast_maker.agents.base import PodcastAgent

class JokesAgent(PodcastAgent):
    def run(self, topic: str, language: str):
        prompt = (
            f"语言: {language}\n"
            f"任务: 生成一段笑话型播客独白，轻松幽默，时长约1-3分钟。\n"
            f"主题: {topic if topic else '不限'}\n"
            f"要求: 单人旁白，不包含对话角色标签；避免不当内容；结尾简短收束。"
        )
        return self.generate_broadcast(prompt, language, "jokes")
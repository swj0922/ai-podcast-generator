from backend.agents.base import PodcastAgent

class BedtimeAgent(PodcastAgent):
    def run(self, topic: str, language: str, audience_age: int | None = None):
        age = audience_age if audience_age else 6
        prompt = (
            f"语言: {language}\n"
            f"任务: 生成儿童睡前故事播客独白，温柔舒缓，用词简单，时长约5-8分钟。\n"
            f"主题: {topic if topic else '不限'}\n"
            f"适龄: {age}岁\n"
            f"要求: 单人旁白；积极、友善；结尾包含助眠提示。"
        )
        return self.generate_broadcast(prompt, language, "bedtime")

    def run_streaming(self, topic: str, language: str, audience_age: int | None = None):
        age = audience_age if audience_age else 6
        prompt = (
            f"语言: {language}\n"
            f"任务: 生成儿童睡前故事播客独白，温柔舒缓，用词简单，时长约5-8分钟。\n"
            f"主题: {topic if topic else '不限'}\n"
            f"适龄: {age}岁\n"
            f"要求: 单人旁白；积极、友善；结尾包含助眠提示。"
        )
        return self.stream_broadcast_tokens(prompt)
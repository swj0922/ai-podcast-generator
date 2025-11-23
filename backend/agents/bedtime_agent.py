from backend.agents.base import PodcastAgent

class BedtimeAgent(PodcastAgent):
    def run(self, topic: str, language: str, audience_age: int | None = None):
        age = audience_age if audience_age else 6
        prompt = (
            f"语言: {language}\n"
            f"任务: 生成儿童睡前故事，温柔舒缓，用词简单，150字以内。\n"
            f"主题: {topic if topic else '不限'}\n"
            f"适龄: {age}岁\n"
            f"要求: 越简单越好，不要超过150字，不要超过150字。"
        )
        return self.generate_broadcast(prompt, language, "bedtime", topic=topic)

    def run_streaming(self, topic: str, language: str, audience_age: int | None = None):
        age = audience_age if audience_age else 6
        prompt = (
            f"语言: {language}\n"
            f"任务: 生成儿童睡前故事播客独白，温柔舒缓，用词简单，150字以内。\n"
            f"主题: {topic if topic else '不限'}\n"
            f"适龄: {age}岁\n"
            f"要求: 越简单越好，不要超过150字，不要超过150字"
        )
        return self.stream_broadcast_tokens(prompt)
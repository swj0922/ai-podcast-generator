import os
import time
from datetime import datetime
from backend.agents.base import PodcastAgent
from backend.agents.bedtime.components import StoryChiefEditorAgent
from backend.agents.bedtime.state import StoryState, EpisodeDraft

class BedtimeAgent(PodcastAgent):
    async def run_streaming(self, topic: str, language: str):
        # Initialize the Chief Editor
        # 从settings_manager获取模型名称，移除环境变量依赖
        from backend.core.settings_manager import settings_manager
        ai_settings = settings_manager.get_ai_settings()
        model_name = ai_settings.get("model", "gemini-2.5-flash")
        
        editor = StoryChiefEditorAgent(model_name)
        state = StoryState(topic=topic, language=language)
        
        # Create output directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = os.path.join("output", "bedtime_stories", timestamp)
        os.makedirs(output_dir, exist_ok=True)
        
        # Initialize story using supervisor mode with streaming
        yield {"type": "status", "text": "正在初始化故事设定 (角色, 世界观, 剧情)...\n"}
        
        # Stream messages from supervisor during initialization
        async for msg in editor.initialize_story(state):
            yield {"type": "status", "text": msg}
        
        yield {"type": "status", "text": "故事设定完成:\n"}
        
        # Save metadata
        with open(os.path.join(output_dir, "metadata.txt"), "w", encoding="utf-8") as f:
            f.write(state.get_context_str())

        # Generate episodes using supervisor mode
        for i in range(1, state.total_episodes + 1):
            yield {"type": "status", "text": f"\n正在生成第 {i} 集...\n"}
            
            # Stream messages from supervisor during episode generation
            draft = None
            async for item in editor.run_episode_cycle(state, i):
                if isinstance(item, str):
                    yield {"type": "status", "text": item}
                else:
                    # It's the draft object
                    draft = item
            
            # Save episode
            if draft and draft.content:
                filename = os.path.join(output_dir, f"episode_{i}.txt")
                with open(filename, "w", encoding="utf-8") as f:
                    f.write(f"Title: {draft.title}\n\n")
                    f.write(draft.content)
                
                # Yield collapsible HTML content
                episode_title = f"第 {i} 集: {draft.title}"
                # 创建可折叠的内容区域
                html_content = f"""
<details>
<summary>{episode_title}</summary>
{draft.content}
</details>
"""
                yield {
                    "type": "content", 
                    "text": html_content,
                    "script_text": ""  # Don't accumulate script text for bedtime stories
                }
                
                # Yield save event with correct topic format
                episode_topic = f"{topic} 第{i}集"
                yield {
                    "type": "save_episode",
                    "title": episode_title,
                    "content": draft.content,
                    "topic": episode_topic
                }
            else:
                yield {"type": "status", "text": f"⚠️ 第 {i} 集生成失败或内容为空\n"}
            
        yield {"type": "status", "text": "\n所有剧集生成完毕。\n"}
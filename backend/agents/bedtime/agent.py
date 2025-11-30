import os
import time
from datetime import datetime
from backend.agents.base import PodcastAgent
from backend.agents.bedtime.components import StoryChiefEditorAgent
from backend.agents.bedtime.state import StoryState

class BedtimeAgent(PodcastAgent):
    def run_streaming(self, topic: str, language: str):
        # Initialize the Chief Editor
        # We assume self.model.model_name is available or we pass a default
        # PodcastAgent stores self.model, but we need the model name string for the new agents
        model_name = os.getenv("MODEL_NAME", "gemini-2.5-flash")
        
        editor = StoryChiefEditorAgent(model_name)
        state = StoryState(topic=topic, language=language)
        
        # Create output directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = os.path.join("output", "bedtime_stories", timestamp)
        os.makedirs(output_dir, exist_ok=True)
        
        # Initialize story using supervisor mode with streaming
        yield {"type": "status", "text": "正在初始化故事设定 (角色, 世界观, 剧情)...\n"}
        
        # Collect messages from supervisor during initialization
        init_messages = []
        def init_callback(msg):
            init_messages.append(msg)
        
        editor.initialize_story(state, yield_callback=init_callback)
        
        # Yield initialization messages
        for msg in init_messages:
            yield {"type": "status", "text": msg}
        
        yield {"type": "status", "text": "故事设定完成:\n"}
        yield {"type": "status", "text": f"角色: {', '.join(state.characters.keys()) if state.characters else '未创建'}\n"}
        yield {"type": "status", "text": f"世界观: {state.world_setting.name if state.world_setting else '未知'}\n"}
        yield {"type": "status", "text": f"剧情梗概: {state.arc_outline[:100] if state.arc_outline else '未创建'}...\n\n"}
        
        # Save metadata
        with open(os.path.join(output_dir, "metadata.txt"), "w", encoding="utf-8") as f:
            f.write(state.get_context_str())

        # Generate episodes using supervisor mode
        for i in range(1, state.total_episodes + 1):
            yield {"type": "status", "text": f"\n正在生成第 {i} 集...\n"}
            
            # Collect messages from supervisor during episode generation
            episode_messages = []
            def episode_callback(msg):
                episode_messages.append(msg)
            
            draft = editor.run_episode_cycle(state, i, yield_callback=episode_callback)
            
            # Yield episode generation messages
            for msg in episode_messages:
                yield {"type": "status", "text": msg}
            
            # Save episode
            if draft and draft.content:
                filename = os.path.join(output_dir, f"episode_{i}.txt")
                with open(filename, "w", encoding="utf-8") as f:
                    f.write(f"Title: {draft.title}\n\n")
                    f.write(draft.content)
                
                # Yield collapsible HTML content
                episode_title = f"第 {i} 集: {draft.title}"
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
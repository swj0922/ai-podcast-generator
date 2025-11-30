import json
from typing import List, Dict, Any
from backend.models.model_manager import model_manager
from backend.agents.bedtime.state import StoryState, CharacterProfile, WorldSetting, EpisodeDraft

class BaseAgent:
    def __init__(self, model_name: str):
        self.model = model_manager.get_model(model_name)
        self.model_name = model_name

    def generate(self, prompt: str) -> str:
        # The model manager only provides stream_generate_content
        print(f"[{self.__class__.__name__}] Generating...")
        try:
            stream = self.model.stream_generate_content(prompt)
            full_response = ""
            for chunk in stream:
                if chunk:
                    full_response += chunk
            return full_response
        except Exception as e:
            print(f"ERROR in generate: {e}")
            return ""

class CharacterAgent(BaseAgent):
    def create_characters(self, state: StoryState, count: int = 3) -> Dict[str, CharacterProfile]:
        prompt = (
            f"You are the Character Agent. Create {count} main characters for a children's bedtime story.\n"
            f"Topic: {state.topic}\n"
            f"Tone: {state.tone}\n"
            f"Language: {state.language}\n\n"
            "Return a JSON list of objects with keys: name, role, personality, appearance, backstory."
        )
        response = self.generate(prompt)
        try:
            # Clean up potential markdown code blocks
            cleaned = response.replace("```json", "").replace("```", "").strip()
            chars_data = json.loads(cleaned)
            characters = {}
            for c in chars_data:
                profile = CharacterProfile(**c)
                characters[profile.name] = profile
            return characters
        except Exception as e:
            print(f"Error parsing characters: {e}")
            return {}

class WorldAgent(BaseAgent):
    def create_world(self, state: StoryState) -> WorldSetting:
        prompt = (
            f"You are the World Agent. Create a setting for a children's bedtime story.\n"
            f"Topic: {state.topic}\n"
            f"Tone: {state.tone}\n"
            f"Language: {state.language}\n\n"
            "Return a JSON object with keys: name, description, rules (list of strings), locations (list of strings)."
        )
        response = self.generate(prompt)
        try:
            cleaned = response.replace("```json", "").replace("```", "").strip()
            data = json.loads(cleaned)
            return WorldSetting(**data)
        except Exception as e:
            print(f"Error parsing world: {e}")
            return WorldSetting(name="Unknown", description="Failed to generate", rules=[], locations=[])

class ArcAgent(BaseAgent):
    def create_arc(self, state: StoryState) -> str:
        prompt = (
            f"You are the Arc Agent. Create a 3-episode plot arc for a children's bedtime story.\n"
            f"Topic: {state.topic}\n"
            f"Tone: {state.tone}\n"
            f"Characters: {', '.join(state.characters.keys())}\n"
            f"World: {state.world_setting.name if state.world_setting else 'Generic'}\n"
            f"Language: {state.language}\n\n"
            "Provide a high-level summary of the main conflict and resolution, and a brief 1-sentence idea for each of the 3 episodes."
        )
        return self.generate(prompt)

class EpisodeWriterAgent(BaseAgent):
    def write_episode(self, state: StoryState, episode_num: int, outline: str) -> str:
        prompt = (
            f"You are an Episode Writer Agent. Write Episode {episode_num} of the story.\n"
            f"Series Topic: {state.topic}\n"
            f"Series Tone: {state.tone}\n"
            f"Episode Idea: {outline}\n"
            f"Characters: {json.dumps([c.dict() for c in state.characters.values()], ensure_ascii=False)}\n"
            f"World: {state.world_setting.description if state.world_setting else ''}\n"
            f"Language: {state.language}\n\n"
            "Write a gentle, soothing bedtime story episode. Keep it under 500 words."
        )
        return self.generate(prompt)

class StoryChiefEditorAgent(BaseAgent):
    def __init__(self, model_name: str):
        super().__init__(model_name)
        self.character_agent = CharacterAgent(model_name)
        self.world_agent = WorldAgent(model_name)
        self.arc_agent = ArcAgent(model_name)
        self.writer_agent = EpisodeWriterAgent(model_name)

    def initialize_story(self, state: StoryState, yield_callback=None):
        print("Chief Editor: Initializing story...")
        if yield_callback:
            yield_callback("正在初始化故事设定...\n")
        if not state.tone:
            state.tone = "Warm, soothing, whimsical"
        if yield_callback:
            yield_callback("正在生成角色...\n")
        state.characters = self.character_agent.create_characters(state)
        if yield_callback:
            names = ", ".join(state.characters.keys()) if state.characters else "未创建"
            yield_callback(f"角色生成完成: {names}\n")
        if yield_callback:
            yield_callback("正在生成世界观...\n")
        state.world_setting = self.world_agent.create_world(state)
        if yield_callback:
            world_name = state.world_setting.name if state.world_setting else "未知"
            yield_callback(f"世界观生成完成: {world_name}\n")
        if yield_callback:
            yield_callback("正在生成剧情弧线...\n")
        state.arc_outline = self.arc_agent.create_arc(state)
        if yield_callback:
            yield_callback("剧情弧线生成完成\n")
        print("Chief Editor: Story initialization complete.")

    def run_episode_cycle(self, state: StoryState, episode_num: int, yield_callback=None) -> EpisodeDraft:
        print(f"Chief Editor: Starting Episode {episode_num}...")
        if yield_callback:
            yield_callback(f"正在撰写第 {episode_num} 集...\n")
            print(f"state:{state}")
        episode_content = self.writer_agent.write_episode(state, episode_num, state.arc_outline)
        draft = EpisodeDraft(
            episode_number=episode_num,
            title=f"Episode {episode_num}",
            content=episode_content,
            status="approved"
        )
        state.completed_episodes.append(draft)
        if yield_callback:
            yield_callback(f"第 {episode_num} 集写作完成，字数: {len(episode_content)}\n")
        return draft

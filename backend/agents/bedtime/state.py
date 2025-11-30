from typing import List, Dict, Optional
from pydantic import BaseModel

class CharacterProfile(BaseModel):
    name: str
    role: str
    personality: str
    appearance: str
    backstory: str

class WorldSetting(BaseModel):
    name: str
    description: str
    rules: List[str]
    locations: List[str]

class EpisodeDraft(BaseModel):
    episode_number: int
    title: str
    content: str
    status: str = "draft"  # draft, review, approved, revise

class StoryState(BaseModel):
    topic: str
    language: str
    target_audience: str = "children"
    
    # Creative Vision
    tone: str = ""
    themes: List[str] = []
    
    # World & Characters
    characters: Dict[str, CharacterProfile] = {}
    world_setting: Optional[WorldSetting] = None
    
    # Plot
    arc_outline: str = ""
    total_episodes: int = 3
    
    # Progress
    completed_episodes: List[EpisodeDraft] = []
    current_episode_draft: Optional[EpisodeDraft] = None
    
    # Feedback History
    editor_feedback: List[str] = []

    def get_context_str(self) -> str:
        """Returns a string representation of the current state for the LLM context."""
        context = f"Topic: {self.topic}\nLanguage: {self.language}\n"
        if self.tone:
            context += f"Tone: {self.tone}\n"
        if self.characters:
            context += "Characters:\n" + "\n".join([f"- {c.name}: {c.role}" for c in self.characters.values()]) + "\n"
        if self.world_setting:
            context += f"World: {self.world_setting.name}\n"
        if self.arc_outline:
            context += f"Arc: {self.arc_outline}\n"
        context += f"Completed Episodes: {len(self.completed_episodes)}/{self.total_episodes}\n"
        return context

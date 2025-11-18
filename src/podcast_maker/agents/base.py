import os
import time
from podcast_maker.db.model_manager import model_manager

class PodcastAgent:
    def __init__(self, model_name: str):
        self.model = model_manager.get_model(model_name)

    def generate_broadcast(self, prompt: str, language: str, filename_prefix: str):
        ts = time.strftime("%Y%m%d_%H%M%S")
        out_dir = os.path.join("data", "output", "text")
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, f"{ts}_{filename_prefix}_broadcast_script.txt")
        text = self.model.generate_content(prompt, temperature=0.7)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(text)
        return out_path
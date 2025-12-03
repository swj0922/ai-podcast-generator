import os
import datetime
from backend.agents.base import PodcastAgent
from backend.core.pdf_utils import parse_pdf, get_head
from backend.core.utils import parse_script_plan
from backend.agents.paper.prompts import make_plan_prompt, make_initial_dialogue_prompt, make_discuss_prompt
from backend.repositories.vector_store_manager import vector_store_manager
from backend.services.tts_service import process_broadcast_to_speech

class PaperAgent(PodcastAgent):
    def __init__(self, model_name: str):
        super().__init__(model_name)
        self.output_dir = "output"
        os.makedirs(self.output_dir, exist_ok=True)

    async def run_streaming(self, topic: str, language: str):
        # topic is expected to be the pdf_path
        pdf_path = topic
        if not os.path.exists(pdf_path):
             yield {"type": "status", "text": f"错误: 找不到文件 {pdf_path}"}
             return

        yield {"type": "status", "text": "正在解析PDF文件..."}
        timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
        txt_file = os.path.join(self.output_dir, f"text_paper_{timestamp}.txt")
        try:
            txt_file = parse_pdf(pdf_path, txt_file)
        except Exception as e:
            yield {"type": "status", "text": f"解析PDF失败: {str(e)}"}
            return

        with open(txt_file, "r", encoding="utf-8") as file:
            paper_text = file.read()

        # Initialize Vector Store for this paper
        yield {"type": "status", "text": "正在分割论文..."}
        self._initialize_vector_store(paper_text, txt_file)

        # Generate Plan
        yield {"type": "status", "text": "正在生成播客大纲..."}
        # 将完整论文传入prompt
        plan_prompt = make_plan_prompt(paper_text)
        # 根据prompt生成论文大纲
        plan_content = await self._generate_full(plan_prompt)
        plan = parse_script_plan(plan_content)
        print(f"plan: {plan}")
        
        # Yield the plan so frontend can display it
        yield {"type": "plan", "data": plan}
        
        # Initial Dialogue
        yield {"type": "status", "text": "正在生成开场白..."}
        paper_head = get_head(pdf_path)
        initial_dialogue_prompt = make_initial_dialogue_prompt(paper_head)
        
        # Generate and yield initial dialogue
        initial_dialogue = ""
        async for tok in self.model.stream_generate_content(initial_dialogue_prompt):
            if tok:
                initial_dialogue += tok
                yield tok
        
        script = initial_dialogue
        actual_script = initial_dialogue
        
        # Add a newline after intro
        yield "\n\n"

        # Loop sections
        total_sections = len(plan)
        # 对大纲中的每一部分依次生成
        for i, section in enumerate(plan):
            # Convert section dict to string for processing
            if isinstance(section, dict):
                section_text = f"# {section.get('title', '')}\n" + "\n".join([f"- {p}" for p in section.get('points', [])])
            else:
                section_text = str(section)

            yield {"type": "status", "text": f"正在生成第 {i+1}/{total_sections} 部分..."}
            
            # Retrieve context
            additional_context = self._retrieve(section_text)
            print(f"additional_context: {additional_context}")
            # Generate section script
            discuss_prompt = make_discuss_prompt(section_text, actual_script, additional_context)
            
            section_script = ""
            async for tok in self.model.stream_generate_content(discuss_prompt):
                if tok:
                    section_script += tok
                    yield tok
            
            script += "\n" + section_script
            actual_script = section_script
            yield "\n\n"

        # Save script to file
        if not script or not script.strip():
            yield {"type": "status", "text": "错误: 生成的播客脚本为空。可能是模型未返回内容。"}
            return

        script_file = os.path.join(self.output_dir, f"script_{timestamp}.txt")
        with open(script_file, "w", encoding="utf-8") as f:
            f.write(script[:2000])
            
        yield {"type": "status", "text": "正在生成音频..."}
        try:
            audio_path = process_broadcast_to_speech(script_file, output_dir=os.path.join(self.output_dir, "audio"))
            if audio_path:
                yield {"type": "audio", "url": audio_path}
                yield {"type": "status", "text": "音频生成完成！"}
            else:
                yield {"type": "status", "text": "音频生成失败：未生成文件"}
        except Exception as e:
             yield {"type": "status", "text": f"音频生成出错: {str(e)}"}

        yield {"type": "status", "text": "生成完成！"}

    async def _generate_full(self, prompt: str) -> str:
        full = ""
        async for tok in self.model.stream_generate_content(prompt):
            if tok:
                full += tok
        return full

    def _initialize_vector_store(self, text: str, source_name: str):
        chunks = self._split_text(text)
        for c in chunks:
             vector_store_manager.add_podcast_script(
                script_text=c,
                podcast_type="paper_section",
                topic=source_name,
                script_path=source_name,
            )

    def _split_text(self, s: str, chunk_size: int = 1000, chunk_overlap: int = 200):
        chunks = []
        start = 0
        while start < len(s):
            end = start + chunk_size
            chunks.append(s[start:end])
            start += chunk_size - chunk_overlap
        return chunks

    def _retrieve(self, plan: str, top_k: int = 2):
        results = vector_store_manager.search_similar_scripts(
            script_text=plan,
            podcast_type="paper_section",
            similarity_threshold=0.0,
            top_k=top_k,
        )
        return "\n\n".join([r["text"] for r in results][:top_k])

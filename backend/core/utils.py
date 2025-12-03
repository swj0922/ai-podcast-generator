import os


def select_voice_name(podcast_type, tts_cfg):
    if podcast_type == "science":
        return tts_cfg.get("male_voice", "Ethan")
    if podcast_type == "news":
        return tts_cfg.get("news_voice", "News")
    return tts_cfg.get("default_voice", "Cherry")


def chunk_text(text, max_len=500):
    s = (text or "").strip()
    if not s:
        return []
    try:
        import re
        sentences = re.split(r"(?<=[。！？!?])\s+|\n+", s)
    except Exception:
        sentences = [s]
    chunks = []
    buf = ""
    for t in sentences:
        t = t.strip()
        if not t:
            continue
        if len(t) > max_len:
            i = 0
            while i < len(t):
                chunks.append(t[i:i+max_len])
                i += max_len
            continue
        if not buf:
            buf = t
        elif len(buf) + 1 + len(t) <= max_len:
            buf = buf + " " + t
        else:
            chunks.append(buf)
            buf = t
    if buf:
        chunks.append(buf)
    return chunks


def get_media_type_by_ext(path):
    p = str(path or "").lower()
    if p.endswith(".mp3"):
        return "audio/mpeg"
    if p.endswith(".wav"):
        return "audio/wav"
    if p.endswith(".pcm"):
        return "audio/pcm"
    return "application/octet-stream"



def parse_script_plan(ai_message: str) -> list:
    import re
    sections = []
    current_section = None

    lines = ai_message.strip().splitlines()
    # lines = lines[1:] # Why skip first line? Maybe it's "Here is the plan:"? Let's keep it safe.
    # 匹配"#"
    header_pattern = re.compile(r"^#+\s*(.*)")
    # 匹配"-"
    bullet_pattern = re.compile(r"^-\s*(.*)")

    for line in lines:
        header_match = header_pattern.match(line)
        bullet_match = bullet_pattern.match(line)
        # 如果行匹配标题模式，创建新章节
        if header_match:
            if current_section:
                # 如果已有当前章节，先将其添加到sections列表
                sections.append(current_section)
            # 创建新章节字典，包含标题和空列表
            current_section = {"title": header_match.group(1), "points": []}
        # 将列表项添加到当前章节的points列表
        elif bullet_match and current_section:
            current_section["points"].append(bullet_match.group(1))
    # 处理最后一个章节       
    if current_section:
        sections.append(current_section)
    return sections


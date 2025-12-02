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


def infer_podcast_type(message):
    m = (message or "").lower()
    if ("笑话" in message) or ("joke" in m):
        return "jokes"
    if ("睡前" in message) or ("bedtime" in m):
        return "bedtime"
    if ("科普" in message) or ("science" in m):
        return "science"
    return "news"


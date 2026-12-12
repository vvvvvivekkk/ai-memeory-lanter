"""
AI brain — the companion that asks questions and writes the memory story.

Owner: Vivek

Providers (chosen on the Models page, or LLM_PROVIDER in .env):
  gemini - Google Gemini (free key). Sees the photo (vision) + writes in any language.
  ollama - Local model on this laptop (offline). Vision if the model supports it
           (gemma3, llava, qwen2.5vl, minicpm-v, llama3.2-vision).
  none   - No LLM: a gentle built-in question bank, and the elder's own words as the story.
  auto   - Gemini if a key is set, else Ollama if running with a model, else none.

Every call returns which provider/model answered and how long it took, so the
UI can show the audience what the AI is doing.
"""
import base64
import json
import re
import time
from pathlib import Path

import requests

from app import settings_store

DIALECT_NAMES = {
    "mandarin": "Mandarin Chinese (Taiwan, Traditional characters)",
    "taiwanese": "Taiwanese Hokkien (written in Traditional Chinese characters)",
    "hakka": "Taiwanese Hakka (written in Traditional Chinese characters)",
}
VISION_HINTS = ("llava", "vision", "-vl", "vl:", "gemma3", "minicpm-v", "moondream", "bakllava",
                "qwen2.5vl", "qwen2.5-vl", "granite3.2-vision", "llama4", "mistral-small3")


# ======================================================================
# Provider plumbing
# ======================================================================
def ollama_status(s=None) -> dict:
    s = s or settings_store.get()
    try:
        r = requests.get(f"{s['ollama_url'].rstrip('/')}/api/tags", timeout=1.5)
        r.raise_for_status()
        models = []
        for m in r.json().get("models", []):
            name = m.get("name", "")
            models.append({
                "name": name,
                "size_gb": round((m.get("size") or 0) / 1e9, 1),
                "family": (m.get("details") or {}).get("family", ""),
                "params": (m.get("details") or {}).get("parameter_size", ""),
                "vision": any(h in name.lower() for h in VISION_HINTS),
            })
        return {"running": True, "models": models}
    except Exception:
        return {"running": False, "models": []}


def _ollama_has(model: str, status: dict) -> bool:
    names = {m["name"] for m in status["models"]}
    return model in names or f"{model}:latest" in names


def _pick_ollama(s, st):
    """The chosen model if it is downloaded, otherwise the best one that is (vision models first)."""
    if _ollama_has(s["ollama_model"], st):
        return s["ollama_model"]
    chat = [m for m in st["models"] if "embed" not in m["name"].lower()]
    vision = [m for m in chat if m["vision"]]
    return (vision or chat or [{"name": None}])[0]["name"]


def active(s=None) -> dict:
    """Which provider + model will actually be used right now."""
    s = s or settings_store.get()
    p = s["llm_provider"]
    if p == "gemini" and s["gemini_api_key"]:
        return {"provider": "gemini", "model": s["gemini_model"], "vision": True}
    if p in ("ollama", "auto"):
        if p == "auto" and s["gemini_api_key"]:
            return {"provider": "gemini", "model": s["gemini_model"], "vision": True}
        st = ollama_status(s)
        model = _pick_ollama(s, st) if st["running"] else None
        if model:
            return {"provider": "ollama", "model": model,
                    "vision": any(h in model.lower() for h in VISION_HINTS)}
        return {"provider": "none", "model": None, "vision": False,
                "reason": "Ollama is not running" if not st["running"] else "No Ollama model downloaded yet"}
    return {"provider": "none", "model": None, "vision": False}


def warm_up():
    """Load the Ollama model into the GPU at startup so the first question is fast."""
    try:
        a = active()
        if a["provider"] == "ollama":
            s = settings_store.get()
            requests.post(f"{s['ollama_url'].rstrip('/')}/api/generate",
                          json={"model": a["model"], "prompt": "", "keep_alive": "30m"}, timeout=180)
            print(f"[llm] Ollama {a['model']} loaded and ready")
    except Exception as e:
        print(f"[llm] warm-up skipped: {e}")


def _parse_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    m = re.search(r"\{.*\}", text, re.DOTALL)
    return json.loads(m.group(0) if m else text)


def _b64(path: Path) -> str:
    return base64.b64encode(Path(path).read_bytes()).decode()


def _gemini(prompt, image, s, json_mode=True):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{s['gemini_model']}:generateContent"
    parts = []
    if image:
        parts.append({"inline_data": {"mime_type": "image/jpeg", "data": _b64(image)}})
    parts.append({"text": prompt})
    body = {"contents": [{"parts": parts}], "generationConfig": {"temperature": 0.8}}
    if json_mode:
        body["generationConfig"]["responseMimeType"] = "application/json"
    r = requests.post(url, params={"key": s["gemini_api_key"]}, json=body, timeout=90)
    if not r.ok:
        try:
            msg = r.json()["error"]["message"]
        except Exception:
            msg = r.text[:200]
        raise RuntimeError(f"Gemini: {msg}")
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]


def _ollama(prompt, image, model, s, json_mode=True):
    body = {"model": model, "prompt": prompt, "stream": False, "keep_alive": "30m",
            "options": {"temperature": 0.8}}
    if json_mode:
        body["format"] = "json"
    if image:
        body["images"] = [_b64(image)]
    r = requests.post(f"{s['ollama_url'].rstrip('/')}/api/generate", json=body, timeout=300)
    if not r.ok:
        raise RuntimeError(f"Ollama: {r.text[:200]}")
    return r.json()["response"]


try:  # small local models sometimes answer in Simplified Chinese — convert to Taiwan Traditional
    from opencc import OpenCC
    _cc = OpenCC("s2twp")
except Exception:
    _cc = None


def _to_traditional(v):
    if _cc is None:
        return v
    if isinstance(v, str):
        return _cc.convert(v)
    if isinstance(v, dict):
        return {k: _to_traditional(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_to_traditional(x) for x in v]
    return v


def complete(prompt: str, image: Path = None, json_mode: bool = True) -> dict:
    """
    Ask the active LLM. Returns
      {"ok", "data" (dict or str), "provider", "model", "ms", "used_image", "error"}
    Never raises — on failure ok=False and the caller uses its offline fallback.
    """
    s = settings_store.get()
    a = active(s)
    out = {"ok": False, "data": None, "provider": a["provider"], "model": a["model"],
           "ms": 0, "used_image": False, "error": a.get("reason")}
    if a["provider"] == "none":
        return out
    use_image = bool(image and a["vision"] and Path(image).exists())
    t0 = time.time()
    try:
        if a["provider"] == "gemini":
            text = _gemini(prompt, image if use_image else None, s, json_mode)
        else:
            text = _ollama(prompt, image if use_image else None, a["model"], s, json_mode)
        out["data"] = _to_traditional(_parse_json(text) if json_mode else text.strip())
        out["ok"] = True
        out["used_image"] = use_image
    except Exception as e:
        out["error"] = str(e)[:300]
        print(f"[llm] {a['provider']} failed: {e}")
    out["ms"] = int((time.time() - t0) * 1000)
    return out


# ======================================================================
# 1. The companion asks a question
# ======================================================================
QUESTION_BANK = [
    ("這張照片是在哪裡拍的呢？", "Where was this photo taken?"),
    ("那一天發生了什麼事呢？", "What happened on that day?"),
    ("照片裡的人是誰？您們是什麼關係？", "Who are the people in the photo, and how are you related?"),
    ("那時候您心裡是什麼感覺？", "How did you feel at that time?"),
    ("那裡有什麼聲音或味道，讓您印象很深？", "Was there a sound or smell there that you still remember?"),
    ("如果能回到那一天，您最想做什麼？", "If you could go back to that day, what would you like to do?"),
]

# Generic first questions, used when the AI cannot see the photo — they never guess who is in it.
OPENERS = [
    ("這張照片裡有誰呢？可以跟我介紹一下嗎？", "Who is in this photo? Could you tell me about them?"),
    ("看到這張照片，您想到了什麼呢？", "When you look at this photo, what comes to mind?"),
    ("這張照片是什麼時候、在哪裡拍的呢？", "When and where was this photo taken?"),
    ("這張照片背後有什麼故事呢？", "Is there a story behind this photo?"),
]

# Family words the AI must not invent (only use them if the elder or family said them first)
RELATION_WORDS = ["阿嬤", "奶奶", "外婆", "阿公", "爺爺", "外公", "媽媽", "母親", "爸爸", "父親", "阿姨", "叔叔",
                  "伯伯", "姑姑", "舅舅", "嬸嬸", "兒子", "女兒", "孫子", "孫女", "先生", "太太", "老婆", "老公",
                  "哥哥", "姊姊", "姐姐", "弟弟", "妹妹", "丈夫", "妻子", "家人", "全家", "親戚", "朋友", "同學"]


def _invents_people(question: str, known_text: str) -> bool:
    return any(w in question and w not in known_text for w in RELATION_WORDS)


QUESTION_PROMPT = """You are "Lantern", a gentle reminiscence-therapy companion sitting with an elderly person
living with dementia. Together you are looking at an old family photograph.
{vision_note}

Family-provided context: year: {year}; place: {place}; people: {people}.
The elder speaks {dialect}.

Conversation so far:
{history}

Ask the NEXT single question. Rules:
- Warm, simple, open-ended, max 25 Chinese characters. One question only.
- Build on what the elder just said (use their own words/names). If nothing yet, start from the photo context.
- Invite senses and feelings (sounds, smells, clothes, food, weather, people).
- Never test their memory, never correct them, never say "do you remember" in a demanding way.
- NEVER assume who is in the photo or how they are related (no 阿嬤/媽媽/孩子 etc.) unless the elder or the
  family context said it. Use the elder's own words for people, places and things.
- Keep it generic and open if unsure, e.g. "那時候發生了什麼事呢？" or "他是誰呢？".

Return ONLY JSON:
{{"question": "<question in {dialect}, Traditional Chinese>",
  "question_en": "<English translation>",
  "photo_observation": "{obs_hint}"}}
"""

VISION_NOTE = "The photo is attached: look at it carefully and describe only what is really visible."
BLIND_NOTE = ("IMPORTANT: you CANNOT see the photo. Never guess or describe what is in it. "
              "Ask open questions that let the elder tell you (who is in it, where, when, what happened), "
              "using only the family-provided context and the conversation.")


def _history_text(turns):
    lines = []
    for t in turns:
        if t.get("question"):
            lines.append(f"Lantern: {t['question']}")
        if t.get("transcript"):
            lines.append(f"Elder: {t['transcript']}")
    return "\n".join(lines) or "(nothing yet — this is the first question)"


def next_question(memory_ctx: dict, turns: list, photo: Path) -> dict:
    """Returns {"question", "question_en", "photo_observation", "provider", "model", "ms", "used_image"}"""
    prompt = QUESTION_PROMPT.format(
        year=memory_ctx.get("year") or "unknown",
        place=memory_ctx.get("place") or "unknown",
        people=memory_ctx.get("people") or "unknown",
        dialect=DIALECT_NAMES.get(memory_ctx.get("dialect"), DIALECT_NAMES["mandarin"]),
        history=_history_text(turns),
        vision_note=VISION_NOTE if active()["vision"] else BLIND_NOTE,
        obs_hint=("<one short English sentence about what you really see in the photo>"
                  if active()["vision"] else ""),
    )
    can_see = active()["vision"]
    if not turns and not can_see:
        # First question with a text-only model: a safe, generic opener (no guessing about the photo).
        import random
        q, q_en = random.choice(OPENERS)
        a = active()
        return {"question": q, "question_en": q_en, "photo_observation": "",
                "provider": "lantern", "model": "starter question", "ms": 0, "used_image": False, "error": None}
    r = complete(prompt, image=photo, json_mode=True)
    known = " ".join([str(memory_ctx.get(k) or "") for k in ("year", "place", "people")] +
                     [t.get("transcript") or "" for t in turns])
    if r["ok"] and isinstance(r["data"], dict) and r["data"].get("question") \
            and not _invents_people(r["data"]["question"], known):
        d = r["data"]
        # Only trust a photo description if the model actually looked at the photo.
        obs = (d.get("photo_observation") or "").strip() if r["used_image"] else ""
        q_en = (d.get("question_en") or "").strip()
        if re.search(r"[\u4e00-\u9fff]", q_en):   # small models sometimes "translate" into Chinese again
            q_en = ""
        return {"question": d["question"].strip(), "question_en": q_en,
                "photo_observation": obs,
                "provider": r["provider"], "model": r["model"], "ms": r["ms"],
                "used_image": r["used_image"], "error": None}
    q, q_en = QUESTION_BANK[len(turns) % len(QUESTION_BANK)]
    return {"question": q, "question_en": q_en, "photo_observation": "",
            "provider": "question bank", "model": None, "ms": 0, "used_image": False,
            "error": r.get("error")}


# ======================================================================
# 2. The story
# ======================================================================
STORY_PROMPT = """You are a warm, respectful storyteller helping a family preserve an elderly relative's memories.

The elder looked at an old family photograph and talked with a companion.
Family-provided context: year: {year}; place: {place}; people: {people}.
The elder speaks {dialect}.

The conversation (speech-to-text, may contain recognition errors — interpret kindly):
{history}

Write a short memory story based ONLY on what the elder said and the context.
Keep their own details, names and feelings. Do not invent major events. Gentle, warm, first-person
or close third-person narration that a grandchild would treasure.

Return ONLY JSON:
{{"title": "<short poetic English title, max 8 words>",
  "title_native": "<the title in Traditional Chinese>",
  "story": "<English story, 100-160 words>",
  "story_native": "<the same story in {dialect}, Traditional Chinese, 120-220 characters>",
  "mood": "<one word: joyful | nostalgic | peaceful | bittersweet | proud>"}}
"""

MAX_LINE = 18


def split_line(text: str):
    """Split a long sentence at punctuation, then hard-wrap anything still too long."""
    parts = [p.strip() for p in re.split(r"(?<=[，,。！？!?；;、])", text or "") if p.strip()]
    out, buf = [], ""
    for p in parts:
        if len(buf) + len(p) <= MAX_LINE:
            buf += p
        else:
            if buf:
                out.append(buf)
            buf = p
    if buf:
        out.append(buf)
    final = []
    for p in out:
        while len(p) > MAX_LINE + 4:
            final.append(p[:MAX_LINE])
            p = p[MAX_LINE:]
        final.append(p)
    return [p.rstrip("，,、") for p in final if p.strip("，,、 ")]


def spread_lines(lines, duration: float, offset: float = 0.0):
    """Turn text lines into subtitle cues spread across `duration` seconds (weighted by length)."""
    lines = [piece for l in lines for piece in split_line(str(l))]
    if not lines:
        return []
    duration = max(duration, 1.0)
    weights = [max(len(l), 4) for l in lines]
    total = sum(weights)
    cues, t = [], offset
    for line, w in zip(lines, weights):
        d = duration * w / total
        cues.append({"start": round(t, 2), "end": round(t + d, 2), "text": line})
        t += d
    return cues


def segments_to_cues(segments, offset=0.0):
    cues = []
    for s in segments or []:
        pieces = split_line(s["text"])
        span = max(s["end"] - s["start"], 0.5)
        total = sum(len(p) for p in pieces) or 1
        t = s["start"]
        for p in pieces:
            d = span * len(p) / total
            cues.append({"start": round(offset + t, 2), "end": round(offset + t + d, 2), "text": p})
            t += d
    return cues


SAMPLE_STORY = {
    "title": "A Winter Wedding at the Harbour",
    "title_native": "港邊的冬日婚禮",
    "story": ("On a bright winter morning in 1965, mother stood at the edge of the Kaohsiung harbour, "
              "soon to be a bride. Her sisters rose before dawn to choose the freshest fish for the feast. "
              "Father wore a crisp new suit and could not stop smiling, and the whole courtyard filled with "
              "laughter and the smell of simmering broth."),
    "story_native": ("一九六五年的冬天早晨，媽媽站在高雄港邊，就要當新娘了。姊妹們天還沒亮就起床，"
                     "一起去市場挑最新鮮的魚。爸爸穿著新西裝，笑得合不攏嘴，整個院子充滿了笑聲和燉湯的香味。"),
    "mood": "joyful",
}


def write_story(memory_ctx: dict, turns: list, photo: Path) -> dict:
    """Returns {title, title_native, story, story_native, mood, provider, model, ms, error}"""
    said = [t for t in turns if t.get("transcript")]
    prompt = STORY_PROMPT.format(
        year=memory_ctx.get("year") or "unknown",
        place=memory_ctx.get("place") or "unknown",
        people=memory_ctx.get("people") or "unknown",
        dialect=DIALECT_NAMES.get(memory_ctx.get("dialect"), DIALECT_NAMES["mandarin"]),
        history=_history_text(turns),
    )
    r = complete(prompt, image=photo, json_mode=True)
    if r["ok"] and isinstance(r["data"], dict) and r["data"].get("story_native"):
        d = r["data"]
        return {"title": (d.get("title") or "A Family Memory").strip(),
                "title_native": (d.get("title_native") or "").strip(),
                "story": (d.get("story") or "").strip(),
                "story_native": d["story_native"].strip(),
                "mood": (d.get("mood") or "nostalgic").strip(),
                "provider": r["provider"], "model": r["model"], "ms": r["ms"], "error": None}

    # Offline: build the story from the elder's own words (or a sample if nothing was said)
    when = " · ".join(x for x in (memory_ctx.get("year"), memory_ctx.get("place")) if x)
    if said and not all(t.get("mock") for t in said):
        words = "。".join(t["transcript"].rstrip("。") for t in said) + "。"
        return {"title": "In Their Own Words" + (f" · {when}" if when else ""),
                "title_native": "親口說的回憶", "story": "", "story_native": words, "mood": "nostalgic",
                "provider": "elder's own words", "model": None, "ms": 0, "error": r.get("error")}
    return {**SAMPLE_STORY, "provider": "sample story", "model": None, "ms": 0, "error": r.get("error")}


# Backwards-compatible single-shot API used by POST /api/story
def generate_story(transcript, year, place, people, dialect, duration=0.0, segments=None) -> dict:
    turns = [{"question": "", "transcript": transcript, "segments": segments or []}]
    st = write_story({"year": year, "place": place, "people": people, "dialect": dialect}, turns, None)
    cues = segments_to_cues(segments) if segments else spread_lines([st["story_native"]], duration)
    return {"title": st["title"], "story": st["story"], "story_native": st["story_native"],
            "subtitle_track": cues, "provider": st["provider"]}


def active_provider() -> str:
    return active()["provider"]


def test_model() -> dict:
    r = complete('Reply with JSON {"reply": "<a one-line warm greeting in Traditional Chinese>"}', json_mode=True)
    reply = r["data"].get("reply") if r["ok"] and isinstance(r["data"], dict) else None
    return {"ok": r["ok"], "provider": r["provider"], "model": r["model"], "ms": r["ms"],
            "reply": reply, "error": r["error"]}

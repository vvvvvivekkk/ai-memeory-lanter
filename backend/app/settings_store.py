"""
Runtime settings that can be changed from the Models page (no restart needed).

Defaults come from backend/.env; anything saved from the UI is stored in
backend/storage/settings.json and takes priority.
"""
import json
import threading

from app import config

FILE = config.STORAGE_DIR / "settings.json"
_lock = threading.Lock()

EDITABLE = {
    "llm_provider",      # auto | gemini | ollama | none
    "gemini_api_key",
    "gemini_model",
    "ollama_url",
    "ollama_model",
    "whisper_model",     # tiny | base | small | medium | large-v3
    "narration",         # bool: add an AI narrator voice to the film
    "tts_voice",         # edge-tts voice name
    "max_questions",     # how many questions the AI asks in a session
    "music",             # auto (match story mood) | off | track id | file:<name>
    "music_volume",      # 0.0 - 0.5, how loud the music is under the voices
    "film_look",         # warm | sepia | clean
}


def _defaults() -> dict:
    return {
        "llm_provider": config.LLM_PROVIDER if config.LLM_PROVIDER != "mock" else "none",
        "gemini_api_key": config.GEMINI_API_KEY,
        "gemini_model": config.GEMINI_MODEL,
        "ollama_url": config.OLLAMA_URL,
        "ollama_model": config.OLLAMA_MODEL,
        "whisper_model": config.WHISPER_MODEL,
        "narration": True,
        "tts_voice": "zh-TW-HsiaoChenNeural",
        "max_questions": 3,
        "music": "auto",
        "music_volume": 0.16,
        "film_look": "warm",
    }


def get() -> dict:
    s = _defaults()
    try:
        if FILE.exists():
            saved = json.loads(FILE.read_text(encoding="utf-8"))
            s.update({k: v for k, v in saved.items() if k in EDITABLE})
    except Exception as e:
        print(f"[settings] could not read {FILE}: {e}")
    return s


def update(patch: dict) -> dict:
    with _lock:
        current = {}
        try:
            if FILE.exists():
                current = json.loads(FILE.read_text(encoding="utf-8"))
        except Exception:
            current = {}
        for k, v in patch.items():
            if k in EDITABLE and v is not None:
                current[k] = v.strip() if isinstance(v, str) else v
        FILE.write_text(json.dumps(current, indent=2, ensure_ascii=False), encoding="utf-8")
    return get()


def public() -> dict:
    """Settings safe to send to the browser (API key masked)."""
    s = get()
    key = s.get("gemini_api_key") or ""
    s["gemini_api_key"] = (key[:4] + "…" + key[-4:]) if len(key) > 10 else ("set" if key else "")
    s["gemini_configured"] = bool(key)
    return s

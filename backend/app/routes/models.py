"""
Models page API — see, configure, download and test every AI model.

  GET  /api/models                  full status of every model
  POST /api/models/settings         save settings (provider, Gemini key, Ollama model, Whisper size…)
  POST /api/models/test             send a tiny prompt to the active LLM
  POST /api/models/ollama/pull      download an Ollama model (streams progress lines)
  POST /api/models/whisper/load     load / download the selected Whisper model now
"""
import json
import time

import requests
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app import settings_store
from app.services import gemini_llm, music_gen, tts, whisper_asr
from app.services.media_utils import ffmpeg_available

router = APIRouter()

SUGGESTED_OLLAMA = [
    {"name": "qwen2.5:3b", "size": "1.9 GB", "note": "Recommended. Small, fast, great Chinese. Text only."},
    {"name": "qwen2.5:1.5b", "size": "1.0 GB", "note": "Smallest. Very fast, simpler stories."},
    {"name": "gemma3:4b", "size": "3.3 GB", "note": "Also sees the photo (vision). Bigger."},
    {"name": "qwen2.5vl:3b", "size": "3.2 GB", "note": "Vision model from Qwen, strong Chinese."},
]
WHISPER_SIZES = [
    {"name": "tiny", "size": "75 MB", "note": "Fastest, rough accuracy"},
    {"name": "base", "size": "145 MB", "note": "Fast"},
    {"name": "small", "size": "460 MB", "note": "Good balance (default)"},
    {"name": "medium", "size": "1.5 GB", "note": "Better Chinese, slower on CPU"},
    {"name": "large-v3", "size": "3 GB", "note": "Best accuracy, needs a GPU"},
]


@router.get("/models")
def models():
    s = settings_store.get()
    a = gemini_llm.active(s)
    return {
        "active_llm": a,
        "settings": settings_store.public(),
        "whisper": {"mode": whisper_asr.active_mode(), "selected": s["whisper_model"],
                    "loaded": whisper_asr.loaded_model(), "device": whisper_asr.model_device(),
                    "sizes": WHISPER_SIZES},
        "ollama": {**gemini_llm.ollama_status(s), "url": s["ollama_url"], "selected": s["ollama_model"],
                   "suggested": SUGGESTED_OLLAMA},
        "gemini": {"configured": bool(s["gemini_api_key"]), "model": s["gemini_model"],
                   "models": ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"]},
        "tts": {"available": tts.available(), "voice": s["tts_voice"], "voices": tts.VOICES,
                "narration": s["narration"]},
        "ffmpeg": ffmpeg_available(),
        "music": {"choice": s["music"], "volume": s["music_volume"], "tracks": music_gen.list_tracks()},
        "film": {"look": s["film_look"], "looks": ["warm", "sepia", "clean"]},
    }


class SettingsIn(BaseModel):
    llm_provider: str | None = None
    gemini_api_key: str | None = None
    gemini_model: str | None = None
    ollama_url: str | None = None
    ollama_model: str | None = None
    whisper_model: str | None = None
    narration: bool | None = None
    tts_voice: str | None = None
    max_questions: int | None = None
    music: str | None = None
    music_volume: float | None = None
    film_look: str | None = None


@router.post("/models/settings")
def save_settings(body: SettingsIn):
    patch = body.model_dump(exclude_none=True)
    if "gemini_api_key" in patch and ("…" in patch["gemini_api_key"] or patch["gemini_api_key"] == "set"):
        patch.pop("gemini_api_key")  # masked value echoed back — keep the stored key
    if "max_questions" in patch:
        patch["max_questions"] = max(1, min(int(patch["max_questions"]), 6))
    if "music_volume" in patch:
        patch["music_volume"] = max(0.0, min(float(patch["music_volume"]), 0.5))
    settings_store.update(patch)
    return models()


@router.get("/music")
def music():
    s = settings_store.get()
    return {"choice": s["music"], "volume": s["music_volume"], "tracks": music_gen.list_tracks()}


@router.post("/models/test")
def test():
    return gemini_llm.test_model()


class PullIn(BaseModel):
    model: str


@router.post("/models/ollama/pull")
def pull(body: PullIn):
    s = settings_store.get()
    url = f"{s['ollama_url'].rstrip('/')}/api/pull"

    def stream():
        try:
            with requests.post(url, json={"model": body.model, "stream": True}, stream=True, timeout=3600) as r:
                if not r.ok:
                    yield json.dumps({"status": "error", "error": r.text[:200]}) + "\n"
                    return
                for line in r.iter_lines():
                    if line:
                        yield line.decode("utf-8", "ignore") + "\n"
            yield json.dumps({"status": "done"}) + "\n"
        except Exception as e:
            yield json.dumps({"status": "error",
                              "error": f"Cannot reach Ollama at {s['ollama_url']} — is it installed and running? ({e})"}) + "\n"

    return StreamingResponse(stream(), media_type="application/x-ndjson")


@router.post("/models/whisper/load")
def load_whisper():
    if whisper_asr.active_mode() != "real":
        return {"ok": False, "error": "faster-whisper is not installed"}
    t0 = time.time()
    try:
        whisper_asr.get_model()
        return {"ok": True, "model": whisper_asr.loaded_model(), "device": whisper_asr.model_device(),
                "ms": int((time.time() - t0) * 1000)}
    except Exception as e:
        return {"ok": False, "error": str(e)[:300]}

"""
Text-to-speech — gives Lantern a voice (questions + film narration).

Uses Microsoft Edge's free neural voices via `edge-tts` (needs internet).
Results are cached in storage/tts/ so the same sentence is only generated once.
If it fails (offline), callers fall back to the browser's built-in voice.
"""
import asyncio
import hashlib
from pathlib import Path

from app.config import STORAGE_DIR

TTS_DIR = STORAGE_DIR / "tts"
TTS_DIR.mkdir(parents=True, exist_ok=True)

VOICES = {
    "zh-TW-HsiaoChenNeural": "曉臻 HsiaoChen — Taiwan, female, warm",
    "zh-TW-HsiaoYuNeural": "曉雨 HsiaoYu — Taiwan, female, gentle",
    "zh-TW-YunJheNeural": "雲哲 YunJhe — Taiwan, male",
    "zh-CN-XiaoxiaoNeural": "曉曉 Xiaoxiao — Mandarin, female",
    "en-US-AriaNeural": "Aria — English, female",
}


def available() -> bool:
    try:
        import edge_tts  # noqa: F401
        return True
    except Exception:
        return False


def synth(text: str, voice: str = "zh-TW-HsiaoChenNeural", rate: str = "-8%") -> Path | None:
    """Return the path of an MP3 of `text`, or None if TTS is unavailable."""
    text = (text or "").strip()
    if not text or not available():
        return None
    key = hashlib.sha1(f"{voice}|{rate}|{text}".encode("utf-8")).hexdigest()[:16]
    out = TTS_DIR / f"{key}.mp3"
    if out.exists() and out.stat().st_size > 1000:
        return out
    try:
        import edge_tts

        async def run():
            await edge_tts.Communicate(text, voice, rate=rate).save(str(out))

        asyncio.run(asyncio.wait_for(run(), timeout=40))
        if out.exists() and out.stat().st_size > 1000:
            return out
    except Exception as e:
        print(f"[tts] failed ({type(e).__name__}): {str(e)[:160]}")
    out.unlink(missing_ok=True)
    return None

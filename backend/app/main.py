"""
FastAPI entry point for AI Memory Lantern.

Run:  uvicorn app.main:app --host 0.0.0.0 --port 8000
      (from the backend/ folder)

If the frontend has been built (frontend/dist exists), it is served from the
same port — so for the demo you only need ONE server: http://localhost:8000

Owner: Huang Shih-Kai (integration lead)
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import STORAGE_DIR, FRONTEND_ORIGIN
from app.models.db import init_db
from app.routes import upload, transcribe, story, render, tiles, session, models
from app.services import whisper_asr, gemini_llm, tts
from app.services.media_utils import ffmpeg_available

FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"


def status_report() -> dict:
    a = gemini_llm.active()
    return {
        "ffmpeg": ffmpeg_available(),
        "whisper": {"mode": whisper_asr.active_mode(), "model": whisper_asr.current_model_name(),
                    "device": whisper_asr.model_device()},
        "llm": {"provider": a["provider"], "model": a["model"], "vision": a["vision"]},
        "tts": tts.available(),
        "frontend_built": FRONTEND_DIST.exists(),
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    from app.services import music_gen
    music_gen.ensure_library_async()      # composes the nostalgic tracks the first time
    import threading
    from app.services import gemini_llm
    threading.Thread(target=gemini_llm.warm_up, daemon=True).start()   # loads Ollama model into the GPU

    def _load_whisper():
        try:
            from app.services import whisper_asr
            if whisper_asr.active_mode() == "real":
                whisper_asr.get_model()
        except Exception as e:
            print(f"[whisper] preload skipped: {e}")
    threading.Thread(target=_load_whisper, daemon=True).start()       # ready before the first answer
    s = status_report()
    print("=" * 62)
    print("  AI Memory Lantern backend")
    print(f"  FFmpeg ........ {'OK' if s['ffmpeg'] else 'MISSING - install FFmpeg!'}")
    print(f"  Whisper ....... {s['whisper']['mode']} ({s['whisper']['model']})")
    print(f"  Story AI ...... {s['llm']['provider']} {s['llm']['model'] or ''}")
    print(f"  Voice (TTS) ... {'edge-tts' if s['tts'] else 'browser voice'}")
    print(f"  Storage ....... {STORAGE_DIR}")
    if s["frontend_built"]:
        print("  Open .......... http://localhost:8000")
    else:
        print("  API docs ...... http://localhost:8000/docs  (frontend: run `npm run dev`)")
    print("=" * 62)
    yield


app = FastAPI(title="AI Memory Lantern", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/files", StaticFiles(directory=str(STORAGE_DIR)), name="files")

for r in (upload, transcribe, story, render, tiles, session, models):
    app.include_router(r.router, prefix="/api")


@app.get("/api/ping")
def ping():
    return {"pong": True}


@app.get("/api/status")
def status():
    return status_report()


# ---- serve the built React app (production / demo mode) ----
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
else:
    @app.get("/", include_in_schema=False)
    def root():
        return {"name": "AI Memory Lantern", "docs": "/docs", **status_report()}

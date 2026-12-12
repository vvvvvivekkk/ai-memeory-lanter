"""Central configuration — loads environment variables from backend/.env."""
import os
import platform
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

# ---------- Paths ----------
STORAGE_DIR = BACKEND_DIR / os.getenv("STORAGE_DIR", "storage")
PHOTOS_DIR = STORAGE_DIR / "photos"
AUDIO_DIR = STORAGE_DIR / "audio"
TILES_DIR = STORAGE_DIR / "tiles"
THUMBS_DIR = STORAGE_DIR / "thumbs"
MUSIC_DIR = STORAGE_DIR / "music"
DB_PATH = STORAGE_DIR / "db.sqlite"
for d in [STORAGE_DIR, PHOTOS_DIR, AUDIO_DIR, TILES_DIR, THUMBS_DIR, MUSIC_DIR]:
    d.mkdir(parents=True, exist_ok=True)
DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

# ---------- LLM (story writing) ----------
# LLM_PROVIDER: auto | gemini | ollama | mock
#   auto = Gemini if a key is set, else Ollama if it is running, else mock
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "auto").strip().lower()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").strip().rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b").strip()

# ---------- Whisper (speech-to-text) ----------
# WHISPER_MODE: auto | real | mock
#   auto = real if faster-whisper is installed, else mock
WHISPER_MODE = os.getenv("WHISPER_MODE", os.getenv("USE_REAL_WHISPER", "auto")).strip().lower()
if WHISPER_MODE == "true":
    WHISPER_MODE = "real"
elif WHISPER_MODE == "false":
    WHISPER_MODE = "mock"
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "small").strip()
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "auto").strip().lower()  # auto | cuda | cpu

# ---------- Video ----------
IS_WINDOWS = platform.system() == "Windows"
SUBTITLE_FONT = os.getenv(
    "SUBTITLE_FONT",
    "Microsoft JhengHei" if IS_WINDOWS else "Noto Sans CJK TC",
).strip()
FFMPEG_BIN = os.getenv("FFMPEG_BIN", "ffmpeg").strip()
FFPROBE_BIN = os.getenv("FFPROBE_BIN", "ffprobe").strip()
KEN_BURNS = os.getenv("KEN_BURNS", "true").strip().lower() == "true"

# ---------- CORS ----------
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").strip()

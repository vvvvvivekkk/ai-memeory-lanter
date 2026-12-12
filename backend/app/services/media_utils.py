"""Small helpers shared by the audio and video services."""
import shutil
import subprocess
from pathlib import Path

from app.config import FFMPEG_BIN, FFPROBE_BIN


def ffmpeg_available() -> bool:
    return shutil.which(FFMPEG_BIN) is not None and shutil.which(FFPROBE_BIN) is not None


def probe_duration(path: Path) -> float:
    """Length of an audio/video file in seconds (0.0 if unknown)."""
    try:
        out = subprocess.run(
            [FFPROBE_BIN, "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            capture_output=True, text=True, timeout=30,
        ).stdout.strip()
        return float(out) if out and out != "N/A" else 0.0
    except Exception:
        return 0.0


def to_wav(src: Path, dst: Path) -> Path:
    """
    Convert any browser recording (webm/ogg/mp4) to 16 kHz mono WAV.
    Browser WebM files often have no duration header; converting fixes that
    and makes both Whisper and FFmpeg happy.
    """
    result = subprocess.run(
        [FFMPEG_BIN, "-y", "-i", str(src), "-ac", "1", "-ar", "16000", str(dst)],
        capture_output=True, text=True, timeout=300,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Audio conversion failed: {result.stderr[-500:]}")
    return dst

"""
Whisper ASR service — converts the elder's recording into text.

Owner: Logesh

Modes (WHISPER_MODE in backend/.env):
  auto  - use real Whisper if `faster-whisper` is installed, otherwise mock
  real  - always use faster-whisper (GPU if available, else CPU)
  mock  - return a sample transcript (no model needed)

The model (default "small", ~460 MB) downloads automatically the first time
and is cached in your user folder. Run `python download_models.py` once to
pre-download it before the demo.
"""
import threading
import wave
from pathlib import Path

import numpy as np

from app.config import WHISPER_MODE, WHISPER_DEVICE
from app import settings_store

_model = None
_model_lock = threading.Lock()
_model_device = None
_model_name = None


def current_model_name():
    return settings_store.get().get("whisper_model") or "small"


def whisper_installed() -> bool:
    try:
        import faster_whisper  # noqa: F401
        return True
    except Exception:
        return False


def active_mode() -> str:
    if WHISPER_MODE == "mock":
        return "mock"
    if WHISPER_MODE == "real":
        return "real"
    return "real" if whisper_installed() else "mock"


def _pick_device():
    if WHISPER_DEVICE in ("cuda", "cpu"):
        return WHISPER_DEVICE
    import platform
    if platform.system() == "Windows":
        # CUDA on Windows needs extra NVIDIA DLLs; CPU is the safe default.
        # Set WHISPER_DEVICE=cuda in .env if you have installed cuBLAS + cuDNN.
        return "cpu"
    try:
        import ctranslate2
        if ctranslate2.get_cuda_device_count() > 0:
            return "cuda"
    except Exception:
        pass
    return "cpu"


SIZES = ["tiny", "base", "small", "medium", "large-v3"]
_low_memory = {}          # chosen size -> smaller size we had to use because RAM was full


def _is_memory_error(e: Exception) -> bool:
    t = str(e).lower()
    return isinstance(e, MemoryError) or "alloc" in t or "memory" in t


def _smaller(name: str):
    if name in SIZES and SIZES.index(name) > 0:
        return SIZES[SIZES.index(name) - 1]
    return None


def _load(name: str, force_cpu: bool = False, local_only: bool = False):
    """Load one Whisper size (thread-safe, cached)."""
    global _model, _model_device, _model_name
    with _model_lock:
        if _model is not None and _model_name == name and not (force_cpu and _model_device != "cpu"):
            return _model
        _model = None
        import gc
        gc.collect()
        from faster_whisper import WhisperModel
        device = "cpu" if force_cpu else _pick_device()
        compute = "float16" if device == "cuda" else "int8"   # int8 = 4x less memory on CPU
        try:
            _model = WhisperModel(name, device=device, compute_type=compute, cpu_threads=4, num_workers=1,
                                  local_files_only=local_only)
        except Exception as e:
            if device != "cuda" or local_only:
                raise
            print(f"[whisper] CUDA failed ({e}); falling back to CPU")   # missing NVIDIA DLLs on Windows
            device = "cpu"
            _model = WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=4, num_workers=1)
        _model_device, _model_name = device, name
        print(f"[whisper] Loaded '{name}' on {device}")
        return _model


def get_model(force_cpu: bool = False):
    """
    The model chosen on the Models page — or, if the computer is low on memory,
    the next smaller one that fits (small -> base -> tiny) instead of crashing.
    """
    chosen = current_model_name()
    name = _low_memory.get(chosen, chosen)
    fallback = name != chosen
    while True:
        try:
            # when falling back, only use models already on disk (the disk may be full);
            # "tiny" (75 MB) is the one exception we will still download
            return _load(name, force_cpu, local_only=fallback and name != "tiny")
        except Exception as e:
            nxt = _smaller(name)
            low = _is_memory_error(e) or "space" in str(e).lower() or "os error 112" in str(e).lower()
            not_cached = fallback and ("local" in str(e).lower() or "cache" in str(e).lower()
                                       or "not found" in str(e).lower() or "snapshot" in str(e).lower())
            if not ((low or not_cached) and nxt):
                raise
            print(f"[whisper] cannot use '{name}' ({str(e)[:120]}); trying '{nxt}'")
            name, fallback = nxt, True
            _low_memory[chosen] = nxt


def model_device():
    return _model_device


def loaded_model():
    return _model_name if _model is not None else None


def load_wav(path: Path) -> np.ndarray:
    """
    Read a 16 kHz mono 16-bit WAV (what media_utils.to_wav produces) into float32.
    Passing an array to Whisper avoids PyAV decoding, which breaks across versions.
    """
    with wave.open(str(path), "rb") as w:
        frames = w.readframes(w.getnframes())
        channels = w.getnchannels()
    audio = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    if channels > 1:
        audio = audio.reshape(-1, channels).mean(axis=1)
    return audio


# ---------- Mock data ----------
MOCK_TRANSCRIPTS = {
    "taiwanese": "阿母佇 1965 年彼个冬天結婚，佇高雄港邊。彼日天氣誠好，透早起來，姊妹仔鬥陣去買魚，閣有買一寡菜。"
                 "阿爸穿一軀新西裝，看起來誠緣投。嬸婆攏來，大家鬥陣食飯，誠鬧熱。",
    "mandarin": "1965 年的那個冬天，媽媽在高雄港邊結婚。那天天氣很好，一早姊妹們一起去買魚，還買了一些菜。"
                "爸爸穿著新西裝，看起來很帥。親戚們都來了，大家一起吃飯，很熱鬧。",
    "hakka": "1965 年个冬天，姆媽在高雄港邊結婚。該日天氣當好，朝晨起來，姊妹共下去買魚，還買一些菜。"
             "阿爸著一身新西裝，看起來當緣投。親戚都來了，大家共下食飯，當鬧熱。",
}
MOCK_EN = ("In the winter of 1965, Mum got married at the Kaohsiung harbour. The weather was lovely. "
           "That morning the sisters went together to buy fish and vegetables. Dad wore a new suit and "
           "looked so handsome. All the relatives came and everyone ate together — it was very lively.")


def _run(model, audio):
    # Whisper has no separate Taiwanese/Hakka code — Chinese ("zh") works best for all three.
    segments, _info = model.transcribe(
        audio,
        language="zh",
        beam_size=2,          # small beam = less memory and faster on CPU
        vad_filter=True,
        initial_prompt="以下是繁體中文的回憶故事。",  # nudges output toward Traditional Chinese
    )
    out = []
    for seg in segments:  # generator: the real work happens here
        text = seg.text.strip()
        if text:
            out.append({"start": round(seg.start, 2), "end": round(seg.end, 2), "text": text})
    return out


def transcribe(wav_path: Path, dialect: str = "mandarin", duration: float = 0.0) -> dict:
    """
    Transcribe a 16 kHz WAV file.
    Returns {"transcript", "transcript_en", "duration_seconds", "confidence", "segments", "mode"}
    """
    if active_mode() == "mock":
        return {
            "transcript": MOCK_TRANSCRIPTS.get(dialect, MOCK_TRANSCRIPTS["mandarin"]),
            "transcript_en": MOCK_EN,
            "duration_seconds": duration,
            "confidence": 0.95,
            "segments": [],
            "mode": "mock",
            "mock": True,
        }

    audio = load_wav(wav_path)
    try:
        segs = _run(get_model(), audio)
    except Exception as e:
        if model_device() == "cuda":
            print(f"[whisper] GPU transcription failed ({e}); retrying on CPU")
            segs = _run(get_model(force_cpu=True), audio)
        elif _is_memory_error(e) and _smaller(_model_name or current_model_name()):
            # ran out of memory in the middle of transcribing: use a smaller model and retry once
            small = _smaller(_model_name or current_model_name())
            print(f"[whisper] out of memory while transcribing; retrying with '{small}'")
            _low_memory[current_model_name()] = small
            segs = _run(get_model(), audio)
        else:
            raise
    transcript = "".join(s["text"] for s in segs).strip()
    return {
        "transcript": transcript or "(沒有聽到聲音 — no speech detected)",
        "transcript_en": None,
        "duration_seconds": duration or len(audio) / 16000.0,
        "confidence": None,
        "segments": segs,
        "mode": "real",
    }

"""
Pre-download the Whisper speech model so the demo works without waiting.
Run once from the backend folder:   python download_models.py
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from app.config import WHISPER_MODEL  # noqa: E402

print(f"Downloading Whisper model '{WHISPER_MODEL}' (first time only, a few hundred MB)...")
try:
    from app.services.whisper_asr import get_model, model_device
    get_model()
    print(f"OK - Whisper '{WHISPER_MODEL}' ready on {model_device()}")
except ImportError:
    print("faster-whisper is not installed. Run:  pip install faster-whisper")
    sys.exit(1)
except Exception as e:
    print(f"Failed: {e}")
    sys.exit(1)

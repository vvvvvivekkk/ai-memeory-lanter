"""POST /api/transcribe — save the recording, convert to WAV, run Whisper."""
import json
import shutil
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import AUDIO_DIR
from app.models.db import Memory, get_db
from app.models.schemas import TranscribeResponse
from app.services import whisper_asr
from app.services.media_utils import to_wav, probe_duration

router = APIRouter()


@router.post("/transcribe", response_model=TranscribeResponse)
def transcribe_audio(
    memory_id: str = Form(...),
    audio: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    memory = db.get(Memory, memory_id)
    if not memory:
        raise HTTPException(404, "Memory not found")

    ext = Path(audio.filename or "audio.webm").suffix.lower() or ".webm"
    raw = AUDIO_DIR / f"{memory_id}{ext}"
    wav = AUDIO_DIR / f"{memory_id}.wav"
    if raw == wav:
        raw = AUDIO_DIR / f"{memory_id}_orig.wav"

    with open(raw, "wb") as f:
        shutil.copyfileobj(audio.file, f)

    try:
        to_wav(raw, wav)
        duration = probe_duration(wav)
        if duration < 0.5:
            raise HTTPException(400, "Recording is too short — please speak for a few seconds.")
        result = whisper_asr.transcribe(wav, dialect=memory.dialect or "mandarin", duration=duration)
    except HTTPException:
        raise
    except Exception as e:
        memory.status, memory.error = "error", f"transcribe: {e}"
        db.commit()
        raise HTTPException(500, f"Transcription failed: {e}")

    memory.audio_path = f"audio/{raw.name}"
    memory.wav_path = f"audio/{wav.name}"
    memory.transcript = result["transcript"]
    memory.transcript_en = result.get("transcript_en")
    memory.segments_json = json.dumps(result.get("segments", []), ensure_ascii=False)
    memory.duration_seconds = duration
    memory.asr_mode = result["mode"]
    memory.status = "transcribed"
    memory.error = None
    memory.updated_at = datetime.utcnow()
    db.commit()

    return TranscribeResponse(
        memory_id=memory_id,
        transcript=result["transcript"],
        transcript_en=result.get("transcript_en"),
        duration_seconds=duration,
        confidence=result.get("confidence"),
        mode=result["mode"],
    )

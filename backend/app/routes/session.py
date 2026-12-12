"""
The interactive memory session — Lantern asks, the elder answers, Lantern asks again.

  POST /api/memory/{id}/question   AI looks at the photo + conversation, asks the next question
  POST /api/memory/{id}/answer     elder's spoken (or typed) answer → Whisper → added to conversation
  POST /api/memory/{id}/weave      AI writes the memory story from the whole conversation
  POST /api/memory/{id}/film       builds the narrated memory film
  GET  /api/tts?text=...           Lantern's voice (MP3)
"""
import json
import shutil
import time
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app import settings_store
from app.config import AUDIO_DIR, STORAGE_DIR, TILES_DIR
from app.models.db import Memory, get_db
from app.services import gemini_llm, music_gen, tts, video_render, whisper_asr
from app.services.media_utils import probe_duration, to_wav

router = APIRouter()


# ---------------------------------------------------------------- helpers
def _get(db, memory_id) -> Memory:
    m = db.get(Memory, memory_id)
    if not m:
        raise HTTPException(404, "Memory not found")
    return m


def _turns(m: Memory) -> list:
    try:
        return json.loads(m.turns_json or "[]")
    except Exception:
        return []


def _save_turns(m: Memory, turns: list):
    m.turns_json = json.dumps(turns, ensure_ascii=False)


def _log(m: Memory, step: str, info: dict):
    try:
        log = json.loads(m.ai_log_json or "[]")
    except Exception:
        log = []
    log.append({"step": step, **info, "at": datetime.utcnow().isoformat()})
    m.ai_log_json = json.dumps(log, ensure_ascii=False)


def _ctx(m: Memory) -> dict:
    return {"year": m.year, "place": m.place, "people": m.people, "dialect": m.dialect}


def _tts_url(text: str) -> str | None:
    s = settings_store.get()
    p = tts.synth(text, s["tts_voice"])
    return f"/files/tts/{p.name}" if p else None


# ---------------------------------------------------------------- question
@router.post("/memory/{memory_id}/question")
def ask_question(memory_id: str, db: Session = Depends(get_db)):
    m = _get(db, memory_id)
    turns = _turns(m)
    photo = STORAGE_DIR / m.photo_path if m.photo_path else None
    q = gemini_llm.next_question(_ctx(m), [t for t in turns if t.get("transcript")], photo)
    can_see = bool(gemini_llm.active()["vision"])
    if q.get("photo_observation") and not m.photo_observation:
        m.photo_observation = q["photo_observation"]
    if not can_see:
        m.photo_observation = None   # a text-only model must never "describe" the photo

    # open turn waiting for an answer (replace an unanswered one)
    if turns and not turns[-1].get("transcript"):
        turns.pop()
    turns.append({"id": uuid.uuid4().hex[:6], "question": q["question"], "question_en": q["question_en"]})
    _save_turns(m, turns)
    _log(m, "question", {"provider": q["provider"], "model": q["model"], "ms": q["ms"],
                         "used_image": q["used_image"], "error": q.get("error")})
    db.commit()

    s = settings_store.get()
    answered = len([t for t in turns if t.get("transcript")])
    return {**q, "turn": len(turns), "answered": answered, "max_questions": s["max_questions"],
            "photo_observation": m.photo_observation or "", "audio_url": _tts_url(q["question"]),
            "can_see_photo": can_see}


# ---------------------------------------------------------------- answer
@router.post("/memory/{memory_id}/answer")
def answer(memory_id: str, audio: UploadFile = File(None), text: str = Form(""),
           db: Session = Depends(get_db)):
    m = _get(db, memory_id)
    turns = _turns(m)
    if not turns or turns[-1].get("transcript"):
        turns.append({"id": uuid.uuid4().hex[:6], "question": "", "question_en": ""})
    turn = turns[-1]
    t0 = time.time()

    if audio is not None and audio.filename:
        ext = Path(audio.filename).suffix.lower() or ".webm"
        raw = AUDIO_DIR / f"{m.id}_{turn['id']}_raw{ext}"
        wav = AUDIO_DIR / f"{m.id}_{turn['id']}.wav"
        with open(raw, "wb") as f:
            shutil.copyfileobj(audio.file, f)
        try:
            to_wav(raw, wav)
        except Exception as e:
            raise HTTPException(400, f"Could not read the recording: {e}")
        dur = probe_duration(wav)
        if dur < 0.7:
            raise HTTPException(400, "That was very short — please speak for a few seconds.")
        try:
            r = whisper_asr.transcribe(wav, dialect=m.dialect or "mandarin", duration=dur)
        except Exception as e:
            print(f"[whisper] transcription failed: {e}")
            low = "memory" in str(e).lower() or "alloc" in str(e).lower()
            raise HTTPException(503, "The computer is out of memory, so speech recognition could not run. "
                                     "Close other big programs (training scripts, many browser tabs) and try again, "
                                     "or tap ⌨️ Type instead." if low else
                                f"Speech recognition failed ({str(e)[:120]}). Try again or tap ⌨️ Type instead.")
        if r["mode"] == "real" and not r.get("segments"):
            # silence or only background noise: don't save it as an answer, ask them to try again
            wav.unlink(missing_ok=True)
            raise HTTPException(422, "Lantern couldn't hear any words 🙉 — please speak a little louder or closer "
                                     "to the microphone and try again (or tap ⌨️ Type instead).")
        turn.update({"audio": f"audio/{wav.name}", "duration": dur, "transcript": r["transcript"],
                     "segments": r.get("segments", []), "asr": r["mode"], "mock": r.get("mock", False)})
        m.asr_mode = r["mode"]
        m.wav_path = m.wav_path or f"audio/{wav.name}"
        info = {"provider": "whisper" if r["mode"] == "real" else "sample",
                "model": whisper_asr.loaded_model() or whisper_asr.current_model_name(),
                "device": whisper_asr.model_device(), "audio_seconds": round(dur, 1)}
    elif text.strip():
        turn.update({"transcript": text.strip(), "segments": [], "typed": True})
        info = {"provider": "typed", "model": None}
    else:
        raise HTTPException(400, "Send a recording or type an answer.")

    info["ms"] = int((time.time() - t0) * 1000)
    _save_turns(m, turns)
    _log(m, "listen", info)
    m.transcript = "\n".join(t["transcript"] for t in turns if t.get("transcript"))
    m.duration_seconds = sum(t.get("duration", 0) for t in turns)
    m.status = "talking"
    db.commit()

    s = settings_store.get()
    answered = len([t for t in turns if t.get("transcript")])
    return {"transcript": turn["transcript"], "turn": len(turns), "answered": answered,
            "max_questions": s["max_questions"], "done": answered >= s["max_questions"], **info}


# ---------------------------------------------------------------- weave story
@router.post("/memory/{memory_id}/weave")
def weave(memory_id: str, db: Session = Depends(get_db)):
    m = _get(db, memory_id)
    turns = [t for t in _turns(m) if t.get("transcript")]
    if not turns:
        raise HTTPException(400, "Answer at least one question first.")
    photo = STORAGE_DIR / m.photo_path if m.photo_path else None
    st = gemini_llm.write_story(_ctx(m), turns, photo)
    m.story_title, m.title_native = st["title"], st["title_native"]
    m.story_text, m.story_native, m.mood = st["story"], st["story_native"], st["mood"]
    m.llm_provider = st["provider"] + (f" · {st['model']}" if st.get("model") else "")
    m.status = "storied"
    _log(m, "story", {"provider": st["provider"], "model": st["model"], "ms": st["ms"], "error": st.get("error")})
    db.commit()
    return st


# ---------------------------------------------------------------- film
class FilmIn(BaseModel):
    music: str | None = None   # override: auto | off | track id | file:<name>
    look: str | None = None    # override: warm | sepia | clean


@router.post("/memory/{memory_id}/film")
def film(memory_id: str, body: FilmIn | None = None, db: Session = Depends(get_db)):
    m = _get(db, memory_id)
    if not m.story_native and not m.transcript:
        raise HTTPException(400, "Weave the story first.")
    s = settings_store.get()
    t0 = time.time()

    turns = [t for t in _turns(m) if t.get("transcript")]
    clips = []
    for t in turns:
        if t.get("audio"):
            p = STORAGE_DIR / t["audio"]
            cues = gemini_llm.segments_to_cues(t.get("segments")) or \
                gemini_llm.spread_lines([t["transcript"]], t.get("duration", 3))
            clips.append({"path": p, "cues": cues})

    narration, narr_ms = None, 0
    story_lines = [m.story_native] if m.story_native else []
    if s["narration"] and m.story_native and m.llm_provider and not m.llm_provider.startswith("elder"):
        t1 = time.time()
        narration = tts.synth(m.story_native, s["tts_voice"], rate="-12%")
        narr_ms = int((time.time() - t1) * 1000)

    meta = " · ".join(x for x in (m.year, m.place, m.people) if x)
    music_choice = (body.music if body and body.music else s["music"])
    music_path, music_id = music_gen.resolve(music_choice, m.mood)
    out = TILES_DIR / f"{m.id}.mp4"
    try:
        r = video_render.render_film(STORAGE_DIR / m.photo_path, clips, narration, story_lines,
                                     m.story_title or "", m.title_native or "", meta, out,
                                     music=music_path, music_volume=s["music_volume"],
                                     look=(body.look if body and body.look else s["film_look"]))
    except Exception as e:
        m.status, m.error = "error", f"film: {str(e)[-400:]}"
        db.commit()
        raise HTTPException(500, f"Film rendering failed: {str(e)[-400:]}")

    m.tile_path = f"tiles/{out.name}"
    m.duration_seconds = r["duration_seconds"]
    m.status, m.error = "ready", None
    _log(m, "film", {"provider": "ffmpeg", "chapters": r["chapters"], "chapter_times": r["chapter_times"],
                     "shots": r["shots"], "look": r["look"], "music": music_gen.label(music_id),
                     "narration": bool(narration), "tts_ms": narr_ms, "ms": int((time.time() - t0) * 1000)})
    db.commit()
    return {"tile_url": f"/files/{m.tile_path}?v={int(time.time())}", "duration_seconds": r["duration_seconds"],
            "chapters": r["chapters"], "narration": bool(narration),
            "music": music_gen.label(music_id), "music_id": music_id, "music_choice": music_choice,
            "shots": r["shots"], "transitions": r["transitions"], "look": r["look"],
            "chapter_times": r["chapter_times"],
            "ms": int((time.time() - t0) * 1000)}


# ---------------------------------------------------------------- voice
class TTSIn(BaseModel):
    text: str


@router.post("/tts")
def speak(body: TTSIn):
    url = _tts_url(body.text)
    if not url:
        raise HTTPException(503, "Online voice unavailable — the browser voice will be used.")
    return {"audio_url": url}

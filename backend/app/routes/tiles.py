"""GET /api/tiles, GET/DELETE /api/tile/{id} — the lantern wall."""
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import STORAGE_DIR
from app.models.db import Memory, get_db
from app.models.schemas import TilesListResponse, TileSummary

router = APIRouter()


def _url(p):
    return f"/files/{p}" if p else None


def _j(v):
    try:
        return json.loads(v) if v else []
    except Exception:
        return []


def to_summary(m: Memory) -> TileSummary:
    return TileSummary(
        memory_id=m.id,
        title=m.story_title or "Untitled memory",
        thumbnail_url=_url(m.thumb_path),
        tile_url=_url(m.tile_path) if m.status == "ready" else None,
        photo_url=_url(m.photo_path),
        duration_seconds=m.duration_seconds or 0.0,
        status=m.status,
        year=m.year, place=m.place, people=m.people, dialect=m.dialect,
        transcript=m.transcript, story=m.story_text, story_native=m.story_native,
        asr_mode=m.asr_mode, llm_provider=m.llm_provider, error=m.error,
        title_native=m.title_native, mood=m.mood, photo_observation=m.photo_observation,
        turns=_j(m.turns_json), ai_log=_j(m.ai_log_json),
        created_at=m.created_at,
    )


@router.get("/tiles", response_model=TilesListResponse)
def list_tiles(db: Session = Depends(get_db)):
    rows = db.query(Memory).order_by(Memory.created_at.desc()).all()
    return TilesListResponse(tiles=[to_summary(m) for m in rows], count=len(rows))


@router.get("/tile/{memory_id}", response_model=TileSummary)
def get_tile(memory_id: str, db: Session = Depends(get_db)):
    m = db.get(Memory, memory_id)
    if not m:
        raise HTTPException(404, "Memory not found")
    return to_summary(m)


@router.delete("/tile/{memory_id}")
def delete_tile(memory_id: str, db: Session = Depends(get_db)):
    """Remove a memory and its files (useful for cleaning up before the demo)."""
    m = db.get(Memory, memory_id)
    if not m:
        raise HTTPException(404, "Memory not found")
    extra = [t.get("audio") for t in _j(m.turns_json)]
    for p in (m.photo_path, m.audio_path, m.wav_path, m.tile_path, m.thumb_path, *extra):
        if p:
            (STORAGE_DIR / p).unlink(missing_ok=True)
    db.delete(m)
    db.commit()
    return {"deleted": memory_id}

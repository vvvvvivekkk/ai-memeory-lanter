"""POST /api/render — legacy one-shot render (used by test_pipeline.py). Builds the memory film."""
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.models.db import Memory, get_db
from app.models.schemas import RenderRequest, RenderResponse
from app.routes.session import film

router = APIRouter()


@router.post("/render", response_model=RenderResponse)
def render_tile(req: RenderRequest, db: Session = Depends(get_db)):
    m = db.get(Memory, req.memory_id)
    if not m:
        raise HTTPException(404, "Memory not found")
    # legacy flow stored a single recording without turns — convert it to one turn
    if not m.turns_json and m.wav_path:
        m.turns_json = json.dumps([{"id": "t1", "question": "", "transcript": m.transcript or "",
                                    "audio": m.wav_path, "duration": m.duration_seconds or 0,
                                    "segments": json.loads(m.segments_json or "[]")}], ensure_ascii=False)
        m.story_native = m.story_native or ""
        db.commit()
    r = film(req.memory_id, None, db)
    return RenderResponse(memory_id=m.id, tile_url=r["tile_url"],
                          thumbnail_url=f"/files/{m.thumb_path}" if m.thumb_path else "",
                          duration_seconds=r["duration_seconds"])

"""POST /api/story — weave transcript + context into a narrated story."""
import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.models.db import Memory, get_db
from app.models.schemas import StoryRequest, StoryResponse, SubtitleCue
from app.services import gemini_llm

router = APIRouter()


@router.post("/story", response_model=StoryResponse)
def generate_story(req: StoryRequest, db: Session = Depends(get_db)):
    memory = db.get(Memory, req.memory_id)
    if not memory:
        raise HTTPException(404, "Memory not found")
    if not memory.transcript:
        raise HTTPException(400, "No transcript yet — POST /api/transcribe first.")

    try:
        segments = json.loads(memory.segments_json or "[]")
    except Exception:
        segments = []

    result = gemini_llm.generate_story(
        transcript=memory.transcript,
        year=memory.year, place=memory.place, people=memory.people,
        dialect=memory.dialect or "mandarin",
        duration=memory.duration_seconds or 0.0,
        segments=segments,
    )

    memory.story_title = result["title"]
    memory.story_text = result["story"]
    memory.story_native = result["story_native"]
    memory.subtitle_json = json.dumps(result["subtitle_track"], ensure_ascii=False)
    memory.llm_provider = result["provider"]
    memory.status = "storied"
    memory.updated_at = datetime.utcnow()
    db.commit()

    return StoryResponse(
        memory_id=req.memory_id,
        title=result["title"],
        story=result["story"],
        story_native=result["story_native"],
        subtitle_track=[SubtitleCue(**c) for c in result["subtitle_track"]],
        provider=result["provider"],
    )

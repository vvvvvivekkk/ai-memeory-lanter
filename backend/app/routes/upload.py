"""POST /api/upload — accept a photo + context, create a Memory row."""
import shutil
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import PHOTOS_DIR, THUMBS_DIR
from app.models.db import Memory, get_db
from app.models.schemas import UploadResponse
from app.services import image_proc

router = APIRouter()
ALLOWED_DIALECTS = {"mandarin", "taiwanese", "hakka"}


@router.post("/upload", response_model=UploadResponse)
def upload_memory(
    photo: UploadFile = File(...),
    year: str = Form(""),
    place: str = Form(""),
    people: str = Form(""),
    dialect: str = Form("mandarin"),
    db: Session = Depends(get_db),
):
    if photo.content_type and not photo.content_type.startswith("image/") \
            and photo.content_type != "application/octet-stream":
        raise HTTPException(400, "File must be an image")

    memory_id = "mem_" + uuid.uuid4().hex[:8]
    ext = Path(photo.filename or "upload.jpg").suffix.lower() or ".jpg"
    raw = PHOTOS_DIR / f"{memory_id}_raw{ext}"
    final = PHOTOS_DIR / f"{memory_id}.jpg"
    thumb = THUMBS_DIR / f"{memory_id}_thumb.jpg"

    with open(raw, "wb") as f:
        shutil.copyfileobj(photo.file, f)

    try:
        info = image_proc.preprocess_photo(raw, final)
        image_proc.make_thumbnail(final, thumb)
    except Exception as e:
        raise HTTPException(400, f"Could not process this image: {e}")
    finally:
        raw.unlink(missing_ok=True)

    memory = Memory(
        id=memory_id,
        year=year.strip(), place=place.strip(), people=people.strip(),
        dialect=dialect if dialect in ALLOWED_DIALECTS else "mandarin",
        photo_path=f"photos/{memory_id}.jpg",
        thumb_path=f"thumbs/{memory_id}_thumb.jpg",
        faces_detected=info["faces_detected"],
        status="created",
        created_at=datetime.utcnow(),
    )
    db.add(memory)
    db.commit()

    return UploadResponse(
        memory_id=memory_id,
        photo_url=f"/files/photos/{memory_id}.jpg",
        faces_detected=info["faces_detected"],
        created_at=memory.created_at,
    )

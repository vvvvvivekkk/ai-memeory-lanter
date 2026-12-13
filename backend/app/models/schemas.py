"""Pydantic models — the shapes of API requests and responses."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    memory_id: str
    photo_url: str
    faces_detected: int = 0
    created_at: datetime


class TranscribeResponse(BaseModel):
    memory_id: str
    transcript: str
    transcript_en: Optional[str] = None
    duration_seconds: float
    confidence: Optional[float] = None
    mode: str


class StoryRequest(BaseModel):
    memory_id: str


class SubtitleCue(BaseModel):
    start: float
    end: float
    text: str


class StoryResponse(BaseModel):
    memory_id: str
    title: str
    story: str
    story_native: Optional[str] = None
    subtitle_track: List[SubtitleCue] = Field(default_factory=list)
    provider: str


class RenderRequest(BaseModel):
    memory_id: str


class RenderResponse(BaseModel):
    memory_id: str
    tile_url: str
    thumbnail_url: str
    duration_seconds: float


class TileSummary(BaseModel):
    memory_id: str
    title: Optional[str] = None
    thumbnail_url: Optional[str] = None
    tile_url: Optional[str] = None
    photo_url: Optional[str] = None
    duration_seconds: float = 0.0
    status: str
    year: Optional[str] = None
    place: Optional[str] = None
    people: Optional[str] = None
    dialect: Optional[str] = None
    transcript: Optional[str] = None
    story: Optional[str] = None
    story_native: Optional[str] = None
    asr_mode: Optional[str] = None
    llm_provider: Optional[str] = None
    error: Optional[str] = None
    title_native: Optional[str] = None
    mood: Optional[str] = None
    photo_observation: Optional[str] = None
    turns: list = Field(default_factory=list)
    ai_log: list = Field(default_factory=list)
    created_at: datetime


class TilesListResponse(BaseModel):
    tiles: List[TileSummary]
    count: int

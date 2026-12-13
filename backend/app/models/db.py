"""SQLAlchemy database models and session factory."""
from datetime import datetime
from sqlalchemy import create_engine, Column, String, Integer, Float, Text, DateTime, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import DATABASE_URL

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Memory(Base):
    """One row per memory tile on the lantern wall."""
    __tablename__ = "memories"

    id = Column(String, primary_key=True, index=True)          # "mem_ab12cd34"
    year = Column(String, nullable=True)
    place = Column(String, nullable=True)
    people = Column(String, nullable=True)
    dialect = Column(String, default="mandarin")               # mandarin | taiwanese | hakka

    # file paths relative to STORAGE_DIR
    photo_path = Column(String, nullable=True)
    audio_path = Column(String, nullable=True)                 # original browser recording
    wav_path = Column(String, nullable=True)                   # normalised 16 kHz WAV
    tile_path = Column(String, nullable=True)
    thumb_path = Column(String, nullable=True)
    faces_detected = Column(Integer, default=0)

    # AI results
    transcript = Column(Text, nullable=True)
    transcript_en = Column(Text, nullable=True)
    segments_json = Column(Text, nullable=True)                # Whisper segments (JSON)
    story_title = Column(String, nullable=True)
    story_text = Column(Text, nullable=True)
    story_native = Column(Text, nullable=True)
    subtitle_json = Column(Text, nullable=True)
    turns_json = Column(Text, nullable=True)                   # conversation: [{question, transcript, audio, ...}]
    title_native = Column(String, nullable=True)
    mood = Column(String, nullable=True)
    photo_observation = Column(Text, nullable=True)            # what the AI saw in the photo
    ai_log_json = Column(Text, nullable=True)                  # which model did what, how long
    duration_seconds = Column(Float, default=0.0)
    asr_mode = Column(String, nullable=True)                   # real | mock
    llm_provider = Column(String, nullable=True)               # gemini | ollama | mock

    # created -> transcribed -> storied -> ready | error
    status = Column(String, default="created")
    error = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


def init_db():
    Base.metadata.create_all(bind=engine)
    # lightweight migration: add any new columns to an existing database
    existing = {c["name"] for c in inspect(engine).get_columns("memories")}
    with engine.begin() as conn:
        for col in Memory.__table__.columns:
            if col.name not in existing:
                kind = "FLOAT" if isinstance(col.type, Float) else \
                       "INTEGER" if isinstance(col.type, Integer) else \
                       "DATETIME" if isinstance(col.type, DateTime) else "TEXT"
                conn.execute(text(f"ALTER TABLE memories ADD COLUMN {col.name} {kind}"))
                print(f"[db] added column {col.name}")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

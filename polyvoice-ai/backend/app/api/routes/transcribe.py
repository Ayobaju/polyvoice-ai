import tempfile
from typing import Optional

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import Transcript, User
from app.schemas.schemas import TranscriptOut
from app.services.transcription_service import transcribe_audio, SUPPORTED_STT_LANGUAGES
from app.services.storage_service import upload_audio

router = APIRouter(prefix="/api/transcribe", tags=["transcription"])

ALLOWED_EXTENSIONS = {"mp3", "wav", "m4a", "aac", "flac"}


@router.post("", response_model=TranscriptOut)
async def create_transcript(
    file: UploadFile = File(...),
    language_hint: Optional[str] = Form(None),
    title: Optional[str] = Form("Untitled"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    extension = (file.filename or "").rsplit(".", 1)[-1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {extension}")

    if language_hint and language_hint not in SUPPORTED_STT_LANGUAGES:
        raise HTTPException(status_code=400, detail=f"Unsupported language hint: {language_hint}")

    file_bytes = await file.read()

    # Persist to object storage for later playback/export/audit.
    storage_key = upload_audio(file_bytes, extension)

    # faster-whisper needs a local path — write to a temp file for the
    # duration of the transcription call only.
    with tempfile.NamedTemporaryFile(suffix=f".{extension}") as tmp:
        tmp.write(file_bytes)
        tmp.flush()
        result = transcribe_audio(tmp.name, language_hint=language_hint)

    transcript = Transcript(
        owner_id=user.id,
        title=title or "Untitled",
        source_type="upload",
        audio_url=storage_key,
        detected_language=result["detected_language"],
        text=result["text"],
        status="completed",
    )
    db.add(transcript)
    db.commit()
    db.refresh(transcript)
    return transcript


@router.get("", response_model=list[TranscriptOut])
def list_transcripts(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return (
        db.query(Transcript)
        .filter(Transcript.owner_id == user.id)
        .order_by(Transcript.created_at.desc())
        .all()
    )


@router.get("/{transcript_id}", response_model=TranscriptOut)
def get_transcript(transcript_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    transcript = (
        db.query(Transcript)
        .filter(Transcript.id == transcript_id, Transcript.owner_id == user.id)
        .first()
    )
    if not transcript:
        raise HTTPException(status_code=404, detail="Transcript not found")
    return transcript

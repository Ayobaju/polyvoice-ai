from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import Transcript, Translation, User
from app.schemas.schemas import TranslateRequest, TranscriptOut
from app.services.translation_service import translate_to_many

router = APIRouter(prefix="/api/translate", tags=["translation"])

SUPPORTED_TARGET_LANGUAGES = {"en", "yo", "ig", "ha", "fr", "de"}


@router.post("", response_model=TranscriptOut)
def translate(payload: TranslateRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    transcript = (
        db.query(Transcript)
        .filter(Transcript.id == payload.transcript_id, Transcript.owner_id == user.id)
        .first()
    )
    if not transcript:
        raise HTTPException(status_code=404, detail="Transcript not found")

    invalid = set(payload.target_languages) - SUPPORTED_TARGET_LANGUAGES
    if invalid:
        raise HTTPException(status_code=400, detail=f"Unsupported target language(s): {invalid}")

    translations = translate_to_many(
        text=transcript.text or "",
        source_language=transcript.detected_language or "en",
        target_languages=payload.target_languages,
    )

    for lang, text in translations.items():
        db.add(Translation(transcript_id=transcript.id, target_language=lang, text=text))
    db.commit()
    db.refresh(transcript)
    return transcript

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import Transcript, User
from app.schemas.schemas import AIEnrichRequest
from app.services.ai_enrichment_service import enrich

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.post("/enrich")
async def enrich_transcript(payload: AIEnrichRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    transcript = (
        db.query(Transcript)
        .filter(Transcript.id == payload.transcript_id, Transcript.owner_id == user.id)
        .first()
    )
    if not transcript:
        raise HTTPException(status_code=404, detail="Transcript not found")

    try:
        return await enrich(transcript.text or "", payload.features)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))

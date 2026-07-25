from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.models import Transcript, User
from app.services.export_service import export_transcript

router = APIRouter(prefix="/api/export", tags=["export"])


@router.get("/{transcript_id}/{fmt}")
def export(transcript_id: str, fmt: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    transcript = (
        db.query(Transcript)
        .filter(Transcript.id == transcript_id, Transcript.owner_id == user.id)
        .first()
    )
    if not transcript:
        raise HTTPException(status_code=404, detail="Transcript not found")

    try:
        content, filename, media_type = export_transcript(
            fmt=fmt, title=transcript.title, text=transcript.text or ""
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

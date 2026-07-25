"""
Pydantic request/response schemas. Separated from ORM models so the
API contract can evolve independently of the DB schema.
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, ConfigDict


# ---------- Auth ----------
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    email: EmailStr
    full_name: Optional[str]
    role: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Transcripts ----------
class TranslationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    target_language: str
    text: str
    created_at: datetime


class TranscriptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    title: str
    source_type: str
    detected_language: Optional[str]
    text: Optional[str]
    status: str
    created_at: datetime
    translations: List[TranslationOut] = []


class TranslateRequest(BaseModel):
    transcript_id: UUID
    target_languages: List[str]


class AIEnrichRequest(BaseModel):
    transcript_id: UUID
    features: List[str]  # e.g. ["summary", "keywords", "sentiment", "action_items"]

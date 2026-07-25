"""
Speech-to-text service built on faster-whisper (CTranslate2 port of
OpenAI Whisper — chosen over vanilla `whisper` for lower memory use
and much faster CPU inference, which matters for cheap deployment
targets like a single small VPS or a Render/Railway instance).

The model is loaded lazily and cached at module scope so it survives
across requests within the same worker process instead of being
reloaded per-call.
"""
from functools import lru_cache
from typing import Optional

from faster_whisper import WhisperModel

from app.core.config import get_settings

settings = get_settings()

# ISO-639-1 codes for the languages this deployment explicitly supports.
SUPPORTED_STT_LANGUAGES = {
    "en": "English",
    "yo": "Yoruba",
    "ig": "Igbo",
    "ha": "Hausa",
}


@lru_cache
def get_model() -> WhisperModel:
    return WhisperModel(
        settings.WHISPER_MODEL_SIZE,
        device=settings.WHISPER_DEVICE,
        compute_type=settings.WHISPER_COMPUTE_TYPE,
    )


def transcribe_audio(file_path: str, language_hint: Optional[str] = None) -> dict:
    """
    Runs transcription on a local audio file path.

    NOTE on Whisper + low-resource African languages: base Whisper's
    training data for Yoruba/Igbo/Hausa is thin, so accuracy on these
    is materially lower than English. For production use, plan to:
      1) fine-tune faster-whisper/whisper on curated Yoruba/Igbo/Hausa
         speech corpora (e.g. Mozilla Common Voice + local datasets), or
      2) fall back to a hybrid pipeline with a language-specific ASR
         model where available.
    This is called out explicitly in the roadmap doc.
    """
    model = get_model()
    segments, info = model.transcribe(
        file_path,
        language=language_hint,
        vad_filter=True,  # voice activity detection: strips silence/noise
        word_timestamps=True,
    )

    full_text_parts = []
    timed_segments = []
    for seg in segments:
        full_text_parts.append(seg.text.strip())
        timed_segments.append({
            "start": seg.start,
            "end": seg.end,
            "text": seg.text.strip(),
        })

    return {
        "text": " ".join(full_text_parts).strip(),
        "detected_language": info.language,
        "language_probability": info.language_probability,
        "segments": timed_segments,
    }

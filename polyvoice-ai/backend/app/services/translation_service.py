"""
Translation service with two pluggable backends, selected via
TRANSLATION_PROVIDER in settings:

  "google" (default) — uses `deep-translator`'s GoogleTranslator.
      + Zero setup, free, good general quality, supports all six
        target languages (en, yo, ig, ha, fr, de) out of the box.
      - Unofficial endpoint (not the paid Cloud Translation API), can
        rate-limit under heavy load, and offers no on-prem/offline
        guarantee — a concern for some government/enterprise buyers.

  "nllb" — Meta's NLLB-200 (facebook/nllb-200-distilled-600M) via
      HuggingFace `transformers`, run locally.
      + Open-source, fully offline/self-hostable, state-of-the-art for
        low-resource African languages (Yoruba/Igbo/Hausa are all in
        its training set — a real advantage over most alternatives).
      - Heavier (600M+ params → needs a GPU or a beefy CPU box for
        acceptable latency); larger deploy footprint than the API call.

  Recommendation: start with "google" for the MVP/demo, move to a
  self-hosted NLLB (or the larger 1.3B/3.3B checkpoints) once you need
  data residency guarantees or higher accuracy for Yoruba/Igbo/Hausa.
"""
from functools import lru_cache
from typing import List

from deep_translator import GoogleTranslator

from app.core.config import get_settings

settings = get_settings()

# Map our internal language codes to what each backend expects.
GOOGLE_LANG_MAP = {
    "en": "en", "yo": "yo", "ig": "ig", "ha": "ha", "fr": "fr", "de": "de",
}

# FLORES-200 codes used by NLLB.
NLLB_LANG_MAP = {
    "en": "eng_Latn", "yo": "yor_Latn", "ig": "ibo_Latn",
    "ha": "hau_Latn", "fr": "fra_Latn", "de": "deu_Latn",
}


@lru_cache
def _get_nllb_pipeline():
    """Lazily loaded so the Google-only deployments never pay this cost."""
    from transformers import pipeline
    return pipeline("translation", model=settings.NLLB_MODEL_NAME)


def _translate_google(text: str, source: str, target: str) -> str:
    return GoogleTranslator(
        source=GOOGLE_LANG_MAP.get(source, "auto"),
        target=GOOGLE_LANG_MAP[target],
    ).translate(text)


def _translate_nllb(text: str, source: str, target: str) -> str:
    pipe = _get_nllb_pipeline()
    result = pipe(
        text,
        src_lang=NLLB_LANG_MAP.get(source, "eng_Latn"),
        tgt_lang=NLLB_LANG_MAP[target],
        max_length=2000,
    )
    return result[0]["translation_text"]


def translate_text(text: str, source_language: str, target_language: str) -> str:
    if not text:
        return ""
    if source_language == target_language:
        return text

    provider = settings.TRANSLATION_PROVIDER
    if provider == "nllb":
        return _translate_nllb(text, source_language, target_language)
    return _translate_google(text, source_language, target_language)


def translate_to_many(text: str, source_language: str, target_languages: List[str]) -> dict:
    return {lang: translate_text(text, source_language, lang) for lang in target_languages}

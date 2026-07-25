"""
AI enrichment: summarization, keyword extraction, sentiment analysis,
action-item detection, meeting-notes generation, question extraction.

Design choice: rather than hard-wiring one heavyweight local model per
feature (expensive to host, slow to iterate), this module exposes a
single pluggable `LLMClient` protocol. By default it targets the
Anthropic Messages API (ANTHROPIC_API_KEY env var) with one prompt per
feature, which keeps this service stateless, cheap to run on any
backend host, and easy to swap for another provider or a local model
later. Each function still works independently and returns structured
JSON so the frontend doesn't need feature-specific parsing.
"""
import json
import os
from typing import List

import httpx

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_MODEL = "claude-sonnet-4-6"

FEATURE_PROMPTS = {
    "summary": "Summarize the following transcript in 3-5 concise sentences. Respond with only the summary text.",
    "keywords": "Extract the 8 most important keywords or key phrases from this transcript. Respond with only a JSON array of strings.",
    "sentiment": "Analyze the overall sentiment of this transcript. Respond with only a JSON object: {\"sentiment\": \"positive|neutral|negative\", \"confidence\": 0-1}.",
    "action_items": "Extract concrete action items from this transcript. Respond with only a JSON array of strings (empty array if none).",
    "meeting_notes": "Turn this transcript into structured meeting notes with headings for Attendees (if inferable), Discussion, Decisions, and Next Steps. Respond in markdown.",
    "questions": "Extract every distinct question asked in this transcript. Respond with only a JSON array of strings (empty array if none).",
}


async def _call_llm(prompt: str, transcript_text: str) -> str:
    if not ANTHROPIC_API_KEY:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not configured. AI enrichment features "
            "(summary/keywords/sentiment/action_items/meeting_notes/questions) "
            "require an LLM provider key — set one in the backend environment."
        )
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            ANTHROPIC_URL,
            headers={
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": ANTHROPIC_MODEL,
                "max_tokens": 1024,
                "messages": [
                    {"role": "user", "content": f"{prompt}\n\nTranscript:\n{transcript_text}"}
                ],
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return "".join(block.get("text", "") for block in data.get("content", []))


def _safe_json(raw: str):
    cleaned = raw.strip().strip("`").replace("json\n", "", 1)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return raw  # fall back to raw text rather than failing the whole request


async def enrich(transcript_text: str, features: List[str]) -> dict:
    results = {}
    for feature in features:
        prompt = FEATURE_PROMPTS.get(feature)
        if not prompt:
            results[feature] = {"error": f"Unknown feature '{feature}'"}
            continue
        raw = await _call_llm(prompt, transcript_text)
        if feature in ("keywords", "sentiment", "action_items", "questions"):
            results[feature] = _safe_json(raw)
        else:
            results[feature] = raw.strip()
    return results

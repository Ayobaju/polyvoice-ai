# Roadmap / Known Limitations

This MVP implements the full pipeline end-to-end. The items below are the
gaps between "working MVP" and the full enterprise/government-grade spec,
in rough priority order.

## Accuracy
- **Fine-tune ASR for Yoruba/Igbo/Hausa.** Base Whisper's coverage of these
  languages is thin; accuracy will lag English noticeably. Fine-tune
  faster-whisper (or use a language-specific model where one exists) on
  Common Voice + locally sourced speech data.
- **Speaker identification/diarization.** Not implemented. `pyannote.audio`
  is the standard open-source option to add as a post-processing step on
  the uploaded audio before/alongside Whisper.
- **Automatic punctuation** is currently whatever Whisper produces natively;
  a dedicated punctuation-restoration pass can improve this for languages
  where Whisper's output is sparse.

## Performance
- **Streaming/live transcription.** The current implementation transcribes
  a complete audio blob after recording stops. True low-latency streaming
  needs a WebSocket endpoint feeding rolling audio chunks into faster-whisper
  (or a streaming-first model), plus a job queue (Celery/RQ + Redis) so
  transcription doesn't block the request thread on longer files.
- **Background processing + caching.** For longer files, move transcription
  to a background worker and poll/return a job id, rather than blocking the
  HTTP request as this MVP does.

## Features not yet built
- Grammar correction as a standalone pass (distinct from Whisper's raw output)
- Meeting notes / action items / keyword extraction / sentiment / question
  extraction are implemented via one shared LLM-backed endpoint
  (`/api/ai/enrich`) rather than dedicated fine-tuned models — swap in
  specialized models later if LLM cost/latency becomes a concern
- Admin dashboard for user/org management
- Multi-tenant organizations and per-org billing
- Alembic migration files (schema currently created via `create_all` in dev)
- Automated test suite (pytest/Playwright scaffolding exists in CI, tests don't yet)

## Nice-to-haves
- Additional export formats (e.g. JSON with word-level timestamps)
- Webhooks for completed transcription jobs
- Real-time collaborative editing of transcripts

"""
Export service: converts a transcript (plus optional word/segment
timestamps) into TXT, PDF, DOCX, SRT, or VTT. Each format is generated
in-memory (BytesIO) so nothing touches disk beyond the temp upload.
"""
import io
from datetime import timedelta
from typing import List, Optional

from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet


def _format_timestamp(seconds: float, vtt: bool = False) -> str:
    td = timedelta(seconds=max(seconds, 0))
    total_ms = int(td.total_seconds() * 1000)
    hours, rem = divmod(total_ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    sep = "." if vtt else ","
    return f"{hours:02}:{minutes:02}:{secs:02}{sep}{ms:03}"


def to_txt(text: str) -> bytes:
    return text.encode("utf-8")


def to_docx(title: str, text: str) -> bytes:
    doc = Document()
    doc.add_heading(title, level=1)
    for paragraph in text.split("\n"):
        if paragraph.strip():
            doc.add_paragraph(paragraph.strip())
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def to_pdf(title: str, text: str) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4)
    styles = getSampleStyleSheet()
    story = [Paragraph(title, styles["Title"])]
    for paragraph in text.split("\n"):
        if paragraph.strip():
            story.append(Paragraph(paragraph.strip(), styles["BodyText"]))
    doc.build(story)
    return buf.getvalue()


def to_srt(segments: List[dict]) -> bytes:
    lines = []
    for i, seg in enumerate(segments, start=1):
        lines.append(str(i))
        lines.append(f"{_format_timestamp(seg['start'])} --> {_format_timestamp(seg['end'])}")
        lines.append(seg["text"])
        lines.append("")
    return "\n".join(lines).encode("utf-8")


def to_vtt(segments: List[dict]) -> bytes:
    lines = ["WEBVTT", ""]
    for seg in segments:
        lines.append(f"{_format_timestamp(seg['start'], vtt=True)} --> {_format_timestamp(seg['end'], vtt=True)}")
        lines.append(seg["text"])
        lines.append("")
    return "\n".join(lines).encode("utf-8")


def export_transcript(fmt: str, title: str, text: str, segments: Optional[List[dict]] = None) -> tuple[bytes, str, str]:
    """Returns (content_bytes, filename, media_type)."""
    segments = segments or []
    fmt = fmt.lower()
    if fmt == "txt":
        return to_txt(text), f"{title}.txt", "text/plain"
    if fmt == "docx":
        return to_docx(title, text), f"{title}.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    if fmt == "pdf":
        return to_pdf(title, text), f"{title}.pdf", "application/pdf"
    if fmt == "srt":
        return to_srt(segments), f"{title}.srt", "application/x-subrip"
    if fmt == "vtt":
        return to_vtt(segments), f"{title}.vtt", "text/vtt"
    raise ValueError(f"Unsupported export format: {fmt}")

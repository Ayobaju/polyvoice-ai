"""
Thin wrapper around an S3-compatible object store for audio files.
Works unchanged against AWS S3, Cloudflare R2, Backblaze B2, or
MinIO (self-hosted) — only the endpoint/credentials in .env change.
"""
import uuid

import boto3
from botocore.client import Config

from app.core.config import get_settings

settings = get_settings()


def _client():
    return boto3.client(
        "s3",
        endpoint_url=settings.STORAGE_ENDPOINT_URL or None,
        aws_access_key_id=settings.STORAGE_ACCESS_KEY or None,
        aws_secret_access_key=settings.STORAGE_SECRET_KEY or None,
        region_name=settings.STORAGE_REGION,
        config=Config(signature_version="s3v4"),
    )


def upload_audio(file_bytes: bytes, extension: str) -> str:
    key = f"audio/{uuid.uuid4()}.{extension}"
    _client().put_object(Bucket=settings.STORAGE_BUCKET, Key=key, Body=file_bytes)
    return key


def presigned_url(key: str, expires_in: int = 3600) -> str:
    return _client().generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.STORAGE_BUCKET, "Key": key},
        ExpiresIn=expires_in,
    )

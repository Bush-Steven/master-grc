import hashlib
import re
from functools import lru_cache
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from supabase import create_client

from app.config import settings
from app.models import AssessmentItem, Evidence
from app.services.assessment_service import get_assessment, record_audit


ALLOWED_TYPES = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".txt": "text/plain",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


@lru_cache
def get_storage_client():
    return create_client(
        settings.supabase_url,
        settings.supabase_secret_key,
    )


def validate_file(filename: str, content_type: str, content: bytes):
    safe_name = Path(filename.replace("\\", "/")).name

    if not safe_name or safe_name in {".", ".."}:
        raise HTTPException(400, "Invalid file name")

    extension = Path(safe_name).suffix.lower()
    expected_type = ALLOWED_TYPES.get(extension)

    if not expected_type or content_type != expected_type:
        raise HTTPException(415, "File type is not allowed")

    if extension == ".pdf" and not content.startswith(b"%PDF-"):
        raise HTTPException(400, "Invalid PDF file")

    if extension == ".png" and not content.startswith(b"\x89PNG\r\n\x1a\n"):
        raise HTTPException(400, "Invalid PNG file")

    if extension in {".jpg", ".jpeg"} and not content.startswith(b"\xff\xd8\xff"):
        raise HTTPException(400, "Invalid JPEG file")

    if extension == ".docx" and not content.startswith(b"PK"):
        raise HTTPException(400, "Invalid DOCX file")

    if extension == ".txt":
        try:
            content.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(400, "Text file must use UTF-8 encoding")

    return safe_name


def upload_evidence(
    db: Session,
    organization_id: UUID,
    user_id: UUID,
    assessment_id: UUID,
    item_id: UUID,
    filename: str,
    content_type: str,
    content: bytes,
    description: str | None,
):
    if not content:
        raise HTTPException(400, "Empty files are not allowed")

    if len(content) > settings.evidence_max_file_size:
        raise HTTPException(413, "File exceeds the 10 MB upload limit")

    safe_name = validate_file(filename, content_type, content)

    assessment = get_assessment(db, organization_id, assessment_id)

    if assessment.status == "completed":
        raise HTTPException(400, "Cannot add evidence to a completed assessment")

    item = db.scalar(
        select(AssessmentItem).where(
            AssessmentItem.id == item_id,
            AssessmentItem.assessment_id == assessment.id,
        )
    )

    if not item:
        raise HTTPException(404, "Assessment item not found")

    evidence_id = uuid4()
    storage_key = (
        f"{organization_id}/{assessment_id}/{item_id}/"
        f"{evidence_id}/{safe_name}"
    )
    checksum = hashlib.sha256(content).hexdigest()

    client = get_storage_client()
    uploaded = False

    try:
        client.storage.from_(settings.evidence_storage_bucket).upload(
            storage_key,
            content,
            file_options={
                "content-type": content_type,
                "upsert": "false",
            },
        )
        uploaded = True

        evidence = Evidence(
            id=evidence_id,
            organization_id=organization_id,
            assessment_item_id=item.id,
            uploaded_by=user_id,
            file_name=safe_name,
            storage_key=storage_key,
            content_type=content_type,
            file_size_bytes=len(content),
            checksum_sha256=checksum,
            description=description,
        )

        db.add(evidence)
        db.flush()

        record_audit(
            db,
            organization_id,
            user_id,
            "evidence.uploaded",
            "evidence",
            evidence.id,
            {
                "file_name": safe_name,
                "file_size_bytes": len(content),
                "checksum_sha256": checksum,
                "assessment_item_id": str(item.id),
            },
        )

        db.commit()
        db.refresh(evidence)
        return evidence

    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        if uploaded:
            try:
                client.storage.from_(
                    settings.evidence_storage_bucket
                ).remove([storage_key])
            except Exception:
                pass
        raise HTTPException(502, "Evidence upload failed")


def create_download_url(
    db: Session,
    organization_id: UUID,
    assessment_id: UUID,
    item_id: UUID,
    evidence_id: UUID,
):
    assessment = get_assessment(db, organization_id, assessment_id)

    item = db.scalar(
        select(AssessmentItem).where(
            AssessmentItem.id == item_id,
            AssessmentItem.assessment_id == assessment.id,
        )
    )

    if not item:
        raise HTTPException(404, "Assessment item not found")

    evidence = db.scalar(
        select(Evidence).where(
            Evidence.id == evidence_id,
            Evidence.organization_id == organization_id,
            Evidence.assessment_item_id == item_id,
        )
    )

    if not evidence:
        raise HTTPException(404, "Evidence not found")

    try:
        result = get_storage_client().storage.from_(
            settings.evidence_storage_bucket
        ).create_signed_url(evidence.storage_key, 300)

        signed_url = (
            result.get("signedURL")
            or result.get("signedUrl")
            or result.get("signed_url")
        )

        if not signed_url:
            raise ValueError("Signed URL missing")

        return {"signed_url": signed_url, "expires_in": 300}

    except Exception:
        raise HTTPException(
            404,
            "Stored file is unavailable. Older metadata-only evidence has no uploaded file.",
        )

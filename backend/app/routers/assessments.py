from uuid import UUID

from fastapi import APIRouter, Depends, status, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session

from app.dependencies import get_db, get_current_user, require_roles
from app.schemas.assessment import (
    AssessmentCreate,
    AssessmentRead,
    AssessmentStatusUpdate,
    AssessmentItemRead,
    AssessmentItemResultUpdate,
    EvidenceRead,
)
from app.services import assessment_service as service
from app.services import evidence_storage as storage_service


router = APIRouter(
    prefix="/organizations/{organization_id}/assessments",
    tags=["Assessments & Evidence"],
)


@router.post(
    "",
    response_model=AssessmentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_assessment(
    organization_id: UUID,
    data: AssessmentCreate,
    db: Session = Depends(get_db),
    user=Depends(require_roles("owner", "admin", "auditor")),
):
    return service.create_assessment(
        db, organization_id, user.user_id, data
    )


@router.get("", response_model=list[AssessmentRead])
def list_assessments(
    organization_id: UUID,
    db: Session = Depends(get_db),
    user=Depends(require_roles("owner", "admin", "auditor", "contributor", "viewer")),
):
    return service.list_assessments(db, organization_id)


@router.get("/{assessment_id}", response_model=AssessmentRead)
def get_assessment(
    organization_id: UUID,
    assessment_id: UUID,
    db: Session = Depends(get_db),
    user=Depends(require_roles("owner", "admin", "auditor", "contributor", "viewer")),
):
    return service.get_assessment(db, organization_id, assessment_id)


@router.patch("/{assessment_id}/status", response_model=AssessmentRead)
def update_assessment_status(
    organization_id: UUID,
    assessment_id: UUID,
    data: AssessmentStatusUpdate,
    db: Session = Depends(get_db),
    user=Depends(require_roles("owner", "admin", "auditor")),
):
    return service.update_assessment_status(
        db, organization_id, user.user_id, assessment_id, data.status
    )


@router.get(
    "/{assessment_id}/items",
    response_model=list[AssessmentItemRead],
)
def list_assessment_items(
    organization_id: UUID,
    assessment_id: UUID,
    db: Session = Depends(get_db),
    user=Depends(require_roles("owner", "admin", "auditor", "contributor", "viewer")),
):
    return service.list_assessment_items(
        db, organization_id, assessment_id
    )


@router.patch(
    "/{assessment_id}/items/{item_id}",
    response_model=AssessmentItemRead,
)
def update_assessment_item(
    organization_id: UUID,
    assessment_id: UUID,
    item_id: UUID,
    data: AssessmentItemResultUpdate,
    db: Session = Depends(get_db),
    user=Depends(require_roles("owner", "admin", "auditor", "contributor")),
):
    return service.update_assessment_item(
        db, organization_id, user.user_id, assessment_id, item_id, data
    )


@router.post(
    "/{assessment_id}/items/{item_id}/evidence",
    response_model=EvidenceRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_evidence(
    organization_id: UUID,
    assessment_id: UUID,
    item_id: UUID,
    file: UploadFile = File(...),
    description: str | None = Form(default=None),
    db: Session = Depends(get_db),
    user=Depends(require_roles("owner", "admin", "auditor", "contributor")),
):
    content = await file.read(10485761)

    if len(content) > 10485760:
        raise HTTPException(413, "File exceeds the 10 MB upload limit")

    return storage_service.upload_evidence(
        db,
        organization_id,
        user.user_id,
        assessment_id,
        item_id,
        file.filename or "",
        file.content_type or "",
        content,
        description,
    )


@router.get(
    "/{assessment_id}/items/{item_id}/evidence/{evidence_id}/download",
)
def download_evidence(
    organization_id: UUID,
    assessment_id: UUID,
    item_id: UUID,
    evidence_id: UUID,
    db: Session = Depends(get_db),
    user=Depends(require_roles("owner", "admin", "auditor", "contributor", "viewer")),
):
    return storage_service.create_download_url(
        db, organization_id, assessment_id, item_id, evidence_id
    )


@router.get(
    "/{assessment_id}/items/{item_id}/evidence",
    response_model=list[EvidenceRead],
)
def list_evidence(
    organization_id: UUID,
    assessment_id: UUID,
    item_id: UUID,
    db: Session = Depends(get_db),
    user=Depends(require_roles("owner", "admin", "auditor", "contributor", "viewer")),
):
    return service.list_evidence(
        db, organization_id, assessment_id, item_id
    )

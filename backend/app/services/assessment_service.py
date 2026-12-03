import json
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Assessment,
    AssessmentItem,
    AuditLog,
    Evidence,
    OrganizationFramework,
    OrganizationControl,
)


def record_audit(
    db: Session,
    organization_id: UUID,
    user_id: UUID,
    action: str,
    resource_type: str,
    resource_id: UUID,
    details: dict,
):
    db.add(
        AuditLog(
            organization_id=organization_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=json.dumps(details, default=str),
        )
    )


def create_assessment(
    db: Session,
    organization_id: UUID,
    user_id: UUID,
    data,
):
    adoption = db.scalar(
        select(OrganizationFramework).where(
            OrganizationFramework.id == data.organization_framework_id,
            OrganizationFramework.organization_id == organization_id,
        )
    )

    if not adoption:
        raise HTTPException(
            status_code=404,
            detail="Adopted framework not found in this organization",
        )

    controls = db.scalars(
        select(OrganizationControl).where(
            OrganizationControl.organization_framework_id == adoption.id
        )
    ).all()

    assessment = Assessment(
        organization_id=organization_id,
        organization_framework_id=adoption.id,
        title=data.title,
        description=data.description,
        assessor_user_id=user_id,
        status="draft",
    )
    db.add(assessment)
    db.flush()

    for control in controls:
        db.add(
            AssessmentItem(
                assessment_id=assessment.id,
                organization_control_id=control.id,
                result="not_tested",
            )
        )

    record_audit(
        db,
        organization_id,
        user_id,
        "assessment.created",
        "assessment",
        assessment.id,
        {
            "title": assessment.title,
            "controls_initialized": len(controls),
        },
    )

    db.commit()
    db.refresh(assessment)
    return assessment


def list_assessments(db: Session, organization_id: UUID):
    return db.scalars(
        select(Assessment)
        .where(Assessment.organization_id == organization_id)
        .order_by(Assessment.created_at.desc())
    ).all()


def get_assessment(
    db: Session,
    organization_id: UUID,
    assessment_id: UUID,
):
    assessment = db.scalar(
        select(Assessment).where(
            Assessment.id == assessment_id,
            Assessment.organization_id == organization_id,
        )
    )
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")
    return assessment


def update_assessment_status(
    db: Session,
    organization_id: UUID,
    user_id: UUID,
    assessment_id: UUID,
    new_status: str,
):
    assessment = get_assessment(db, organization_id, assessment_id)

    allowed = {
        "draft": {"draft", "in_progress"},
        "in_progress": {"in_progress", "completed"},
        "completed": {"completed"},
    }

    if new_status not in allowed[assessment.status]:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid assessment status transition: {assessment.status} -> {new_status}",
        )

    now = datetime.now(timezone.utc)

    if new_status == "in_progress" and assessment.started_at is None:
        assessment.started_at = now

    if new_status == "completed":
        assessment.completed_at = now

    assessment.status = new_status

    record_audit(
        db,
        organization_id,
        user_id,
        "assessment.status_updated",
        "assessment",
        assessment.id,
        {"status": new_status},
    )

    db.commit()
    db.refresh(assessment)
    return assessment


def list_assessment_items(
    db: Session,
    organization_id: UUID,
    assessment_id: UUID,
):
    get_assessment(db, organization_id, assessment_id)

    return db.scalars(
        select(AssessmentItem)
        .join(Assessment, Assessment.id == AssessmentItem.assessment_id)
        .where(
            Assessment.id == assessment_id,
            Assessment.organization_id == organization_id,
        )
        .order_by(AssessmentItem.created_at)
    ).all()


def update_assessment_item(
    db: Session,
    organization_id: UUID,
    user_id: UUID,
    assessment_id: UUID,
    item_id: UUID,
    data,
):
    assessment = get_assessment(db, organization_id, assessment_id)

    if assessment.status == "completed":
        raise HTTPException(
            status_code=400,
            detail="Completed assessments cannot be modified",
        )

    item = db.scalar(
        select(AssessmentItem).where(
            AssessmentItem.id == item_id,
            AssessmentItem.assessment_id == assessment_id,
        )
    )

    if not item:
        raise HTTPException(status_code=404, detail="Assessment item not found")

    item.result = data.result
    item.findings = data.findings
    item.tested_by = user_id
    item.tested_at = datetime.now(timezone.utc)

    record_audit(
        db,
        organization_id,
        user_id,
        "assessment_item.tested",
        "assessment_item",
        item.id,
        {"result": item.result, "findings": item.findings},
    )

    db.commit()
    db.refresh(item)
    return item


def create_evidence(
    db: Session,
    organization_id: UUID,
    user_id: UUID,
    assessment_id: UUID,
    item_id: UUID,
    data,
):
    assessment = get_assessment(db, organization_id, assessment_id)

    if assessment.status == "completed":
        raise HTTPException(
            status_code=400,
            detail="Cannot add evidence to a completed assessment",
        )

    item = db.scalar(
        select(AssessmentItem).where(
            AssessmentItem.id == item_id,
            AssessmentItem.assessment_id == assessment.id,
        )
    )

    if not item:
        raise HTTPException(status_code=404, detail="Assessment item not found")

    evidence = Evidence(
        organization_id=organization_id,
        assessment_item_id=item.id,
        uploaded_by=user_id,
        file_name=data.file_name,
        storage_key=data.storage_key,
        content_type=data.content_type,
        file_size_bytes=data.file_size_bytes,
        checksum_sha256=data.checksum_sha256,
        description=data.description,
    )

    db.add(evidence)
    db.flush()

    record_audit(
        db,
        organization_id,
        user_id,
        "evidence.metadata_created",
        "evidence",
        evidence.id,
        {
            "file_name": evidence.file_name,
            "file_size_bytes": evidence.file_size_bytes,
            "assessment_item_id": str(item.id),
        },
    )

    db.commit()
    db.refresh(evidence)
    return evidence


def list_evidence(
    db: Session,
    organization_id: UUID,
    assessment_id: UUID,
    item_id: UUID,
):
    assessment = get_assessment(db, organization_id, assessment_id)

    item = db.scalar(
        select(AssessmentItem).where(
            AssessmentItem.id == item_id,
            AssessmentItem.assessment_id == assessment.id,
        )
    )

    if not item:
        raise HTTPException(status_code=404, detail="Assessment item not found")

    return db.scalars(
        select(Evidence)
        .where(
            Evidence.organization_id == organization_id,
            Evidence.assessment_item_id == item.id,
        )
        .order_by(Evidence.created_at.desc())
    ).all()

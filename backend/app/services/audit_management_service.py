import json
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.services.notification_service import add_notification

from app.models import (
    Audit,
    AuditFinding,
    CorrectiveAction,
    AuditLog,
    OrganizationMembership,
    AssessmentItem,
    OrganizationControl,
    OrganizationFramework,
)


def record_audit_log(db, organization_id, user_id, action, resource_type, resource_id, details=None):
    db.add(
        AuditLog(
            organization_id=organization_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id is not None else None,
            details=json.dumps(details or {}, default=str),
        )
    )


def validate_member(db, organization_id, user_id):
    if user_id is None:
        return

    membership = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == user_id,
        )
    )
    if not membership:
        raise HTTPException(status_code=400, detail="Assigned user is not an organization member")


def get_audit_or_404(db, organization_id, audit_id):
    audit = db.scalar(
        select(Audit).where(
            Audit.id == audit_id,
            Audit.organization_id == organization_id,
        )
    )
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")
    return audit


def get_finding_or_404(db, organization_id, finding_id):
    finding = db.scalar(
        select(AuditFinding).where(
            AuditFinding.id == finding_id,
            AuditFinding.organization_id == organization_id,
        )
    )
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")
    return finding


def create_audit(db, organization_id, user_id, data):
    validate_member(db, organization_id, data.lead_auditor_id)

    if data.start_date and data.end_date and data.end_date < data.start_date:
        raise HTTPException(status_code=400, detail="End date cannot precede start date")

    audit = Audit(
        organization_id=organization_id,
        created_by=user_id,
        **data.model_dump(),
    )
    db.add(audit)
    db.flush()

    record_audit_log(
        db, organization_id, user_id, "audit.created",
        "audit", audit.id, {"title": audit.title},
    )
    db.commit()
    db.refresh(audit)
    return audit


def list_audits(db, organization_id):
    return list(
        db.scalars(
            select(Audit)
            .where(Audit.organization_id == organization_id)
            .order_by(Audit.created_at.desc())
        ).all()
    )


def get_audit(db, organization_id, audit_id):
    return get_audit_or_404(db, organization_id, audit_id)


def update_audit(db, organization_id, audit_id, user_id, data):
    audit = get_audit_or_404(db, organization_id, audit_id)
    updates = data.model_dump(exclude_unset=True)

    if "lead_auditor_id" in updates:
        validate_member(db, organization_id, updates["lead_auditor_id"])

    start_date = updates.get("start_date", audit.start_date)
    end_date = updates.get("end_date", audit.end_date)
    if start_date and end_date and end_date < start_date:
        raise HTTPException(status_code=400, detail="End date cannot precede start date")

    for key, value in updates.items():
        setattr(audit, key, value)

    record_audit_log(
        db, organization_id, user_id, "audit.updated",
        "audit", audit.id, updates,
    )
    db.commit()
    db.refresh(audit)
    return audit


def create_finding(db, organization_id, audit_id, user_id, data):
    audit = get_audit_or_404(db, organization_id, audit_id)

    if audit.status in ("completed", "cancelled"):
        raise HTTPException(status_code=400, detail="Cannot add findings to a closed audit")

    validate_member(db, organization_id, data.assigned_to_user_id)

    if data.assessment_item_id:
        # Verify assessment item ownership through its assessment.
        from app.models import Assessment
        item = db.scalar(
            select(AssessmentItem)
            .join(Assessment, Assessment.id == AssessmentItem.assessment_id)
            .where(
                AssessmentItem.id == data.assessment_item_id,
                Assessment.organization_id == organization_id,
            )
        )
        if not item:
            raise HTTPException(status_code=400, detail="Assessment item does not belong to this organization")

    if data.organization_control_id:
        control = db.scalar(
            select(OrganizationControl)
            .join(
                OrganizationFramework,
                OrganizationFramework.id == OrganizationControl.organization_framework_id,
            )
            .where(
                OrganizationControl.id == data.organization_control_id,
                OrganizationFramework.organization_id == organization_id,
            )
        )
        if not control:
            raise HTTPException(status_code=400, detail="Control does not belong to this organization")

    finding = AuditFinding(
        organization_id=organization_id,
        audit_id=audit_id,
        created_by=user_id,
        **data.model_dump(),
    )
    db.add(finding)
    db.flush()

    if finding.assigned_to_user_id and finding.assigned_to_user_id != user_id:
        add_notification(
            db, organization_id, finding.assigned_to_user_id,
            "finding_assigned", "Audit finding assigned",
            f"You have been assigned the finding: {finding.title}",
            "audit_finding", str(finding.id),
        )

    record_audit_log(
        db, organization_id, user_id, "finding.created",
        "audit_finding", finding.id, {"title": finding.title, "severity": finding.severity},
    )
    db.commit()
    db.refresh(finding)
    return finding


def list_findings(db, organization_id, audit_id):
    get_audit_or_404(db, organization_id, audit_id)
    return list(
        db.scalars(
            select(AuditFinding)
            .where(
                AuditFinding.organization_id == organization_id,
                AuditFinding.audit_id == audit_id,
            )
            .order_by(AuditFinding.identified_at.desc())
        ).all()
    )


def update_finding(db, organization_id, finding_id, user_id, data):
    finding = get_finding_or_404(db, organization_id, finding_id)
    updates = data.model_dump(exclude_unset=True)

    if "assigned_to_user_id" in updates:
        validate_member(db, organization_id, updates["assigned_to_user_id"])

    if updates.get("assessment_item_id"):
        from app.models import Assessment
        item = db.scalar(
            select(AssessmentItem)
            .join(Assessment, Assessment.id == AssessmentItem.assessment_id)
            .where(
                AssessmentItem.id == updates["assessment_item_id"],
                Assessment.organization_id == organization_id,
            )
        )
        if not item:
            raise HTTPException(status_code=400, detail="Assessment item does not belong to this organization")

    if updates.get("organization_control_id"):
        control = db.scalar(
            select(OrganizationControl)
            .join(
                OrganizationFramework,
                OrganizationFramework.id == OrganizationControl.organization_framework_id,
            )
            .where(
                OrganizationControl.id == updates["organization_control_id"],
                OrganizationFramework.organization_id == organization_id,
            )
        )
        if not control:
            raise HTTPException(status_code=400, detail="Control does not belong to this organization")

    for key, value in updates.items():
        setattr(finding, key, value)

    new_assignee = updates.get("assigned_to_user_id")
    if (
        "assigned_to_user_id" in updates
        and new_assignee
        and new_assignee != user_id
    ):
        add_notification(
            db, organization_id, new_assignee,
            "finding_assigned", "Audit finding assigned",
            f"You have been assigned the finding: {finding.title}",
            "audit_finding", str(finding.id),
        )

    record_audit_log(
        db, organization_id, user_id, "finding.updated",
        "audit_finding", finding.id, updates,
    )
    db.commit()
    db.refresh(finding)
    return finding


def create_corrective_action(db, organization_id, finding_id, user_id, data):
    finding = get_finding_or_404(db, organization_id, finding_id)
    if finding.status in ("resolved", "closed", "accepted"):
        raise HTTPException(status_code=400, detail="Cannot add corrective action to a closed finding")

    validate_member(db, organization_id, data.owner_user_id)

    action = CorrectiveAction(
        organization_id=organization_id,
        finding_id=finding_id,
        created_by=user_id,
        **data.model_dump(),
    )
    db.add(action)
    db.flush()

    if action.owner_user_id and action.owner_user_id != user_id:
        add_notification(
            db, organization_id, action.owner_user_id,
            "corrective_action_assigned", "Corrective action assigned",
            f"You have been assigned the corrective action: {action.title}",
            "corrective_action", str(action.id),
        )

    record_audit_log(
        db, organization_id, user_id, "corrective_action.created",
        "corrective_action", action.id, {"title": action.title},
    )
    db.commit()
    db.refresh(action)
    return action


def list_corrective_actions(db, organization_id, finding_id):
    get_finding_or_404(db, organization_id, finding_id)
    return list(
        db.scalars(
            select(CorrectiveAction)
            .where(
                CorrectiveAction.organization_id == organization_id,
                CorrectiveAction.finding_id == finding_id,
            )
            .order_by(CorrectiveAction.created_at.desc())
        ).all()
    )


def update_corrective_action(db, organization_id, action_id, user_id, data):
    action = db.scalar(
        select(CorrectiveAction).where(
            CorrectiveAction.id == action_id,
            CorrectiveAction.organization_id == organization_id,
        )
    )
    if not action:
        raise HTTPException(status_code=404, detail="Corrective action not found")

    updates = data.model_dump(exclude_unset=True)

    if "owner_user_id" in updates:
        validate_member(db, organization_id, updates["owner_user_id"])

    new_status = updates.get("status")
    if new_status == "completed" and action.status != "completed":
        action.completed_at = datetime.now(timezone.utc)
    elif new_status in ("open", "in_progress", "cancelled"):
        action.completed_at = None

    if new_status == "verified" and action.status != "completed":
        raise HTTPException(status_code=400, detail="Only completed actions can be verified")

    for key, value in updates.items():
        setattr(action, key, value)

    new_owner = updates.get("owner_user_id")
    if "owner_user_id" in updates and new_owner and new_owner != user_id:
        add_notification(
            db, organization_id, new_owner,
            "corrective_action_assigned", "Corrective action assigned",
            f"You have been assigned the corrective action: {action.title}",
            "corrective_action", str(action.id),
        )

    record_audit_log(
        db, organization_id, user_id, "corrective_action.updated",
        "corrective_action", action.id, updates,
    )
    db.commit()
    db.refresh(action)
    return action

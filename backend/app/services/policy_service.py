import json
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.services.notification_service import add_notification

from app.models import (
    Policy,
    PolicyVersion,
    PolicyAcknowledgement,
    OrganizationMembership,
    AuditLog,
)


def record_policy_log(db, organization_id, user_id, action, resource_type, resource_id, details=None):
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
        raise HTTPException(
            status_code=400,
            detail="Assigned user is not an organization member",
        )


def get_policy_or_404(db, organization_id, policy_id):
    policy = db.scalar(
        select(Policy).where(
            Policy.id == policy_id,
            Policy.organization_id == organization_id,
        )
    )

    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    return policy


def create_policy(db, organization_id, user_id, data):
    validate_member(db, organization_id, data.owner_user_id)

    policy = Policy(
        organization_id=organization_id,
        created_by=user_id,
        **data.model_dump(),
    )
    db.add(policy)
    db.flush()

    db.add(
        PolicyVersion(
            policy_id=policy.id,
            version_number=1,
            title=policy.title,
            content=policy.content,
            change_summary="Initial policy version",
            created_by=user_id,
        )
    )

    record_policy_log(
        db, organization_id, user_id,
        "policy.created", "policy", policy.id,
        {"title": policy.title, "version": 1},
    )

    db.commit()
    db.refresh(policy)
    return policy


def list_policies(db, organization_id):
    return list(
        db.scalars(
            select(Policy)
            .where(Policy.organization_id == organization_id)
            .order_by(Policy.created_at.desc())
        ).all()
    )


def get_policy(db, organization_id, policy_id):
    return get_policy_or_404(db, organization_id, policy_id)


def update_policy(db, organization_id, policy_id, user_id, data):
    policy = get_policy_or_404(db, organization_id, policy_id)

    if policy.status != "draft":
        raise HTTPException(
            status_code=400,
            detail="Only draft policies can be edited. Return the policy to draft first.",
        )

    updates = data.model_dump(exclude_unset=True)
    change_summary = updates.pop("change_summary", None)

    # Do not allow null values for required database fields.
    for field in ("title", "category", "content"):
        if field in updates and updates[field] is None:
            raise HTTPException(
                status_code=400,
                detail=f"{field} cannot be null",
            )

    if "owner_user_id" in updates:
        validate_member(db, organization_id, updates["owner_user_id"])

    version_changed = (
        ("title" in updates and updates["title"] != policy.title)
        or ("content" in updates and updates["content"] != policy.content)
    )

    for key, value in updates.items():
        setattr(policy, key, value)

    if version_changed:
        policy.current_version += 1
        db.flush()

        db.add(
            PolicyVersion(
                policy_id=policy.id,
                version_number=policy.current_version,
                title=policy.title,
                content=policy.content,
                change_summary=change_summary or "Policy content updated",
                created_by=user_id,
            )
        )

    record_policy_log(
        db, organization_id, user_id,
        "policy.updated", "policy", policy.id,
        {
            "updated_fields": list(updates.keys()),
            "version": policy.current_version,
        },
    )

    db.commit()
    db.refresh(policy)
    return policy


def update_policy_status(db, organization_id, policy_id, user_id, new_status):
    policy = get_policy_or_404(db, organization_id, policy_id)
    old_status = policy.status

    transitions = {
        "draft": {"in_review"},
        "in_review": {"approved", "draft"},
        "approved": {"published", "draft"},
        "published": {"archived"},
        "archived": set(),
    }

    if new_status not in transitions.get(old_status, set()):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid policy status transition: {old_status} to {new_status}",
        )

    now = datetime.now(timezone.utc)

    if new_status == "approved":
        policy.approved_by = user_id
        policy.approved_at = now

    elif new_status == "draft":
        policy.approved_by = None
        policy.approved_at = None
        policy.published_at = None

    elif new_status == "published":
        if not policy.approved_at or not policy.approved_by:
            raise HTTPException(
                status_code=400,
                detail="Policy must be approved before publication",
            )
        policy.published_at = now

    policy.status = new_status

    record_policy_log(
        db, organization_id, user_id,
        f"policy.{new_status}", "policy", policy.id,
        {"previous_status": old_status, "new_status": new_status},
    )

    db.commit()
    db.refresh(policy)
    return policy


def list_policy_versions(db, organization_id, policy_id):
    policy = get_policy_or_404(db, organization_id, policy_id)

    return list(
        db.scalars(
            select(PolicyVersion)
            .where(PolicyVersion.policy_id == policy.id)
            .order_by(PolicyVersion.version_number.desc())
        ).all()
    )


def assign_policy(db, organization_id, policy_id, user_id, target_user_id):
    policy = get_policy_or_404(db, organization_id, policy_id)

    if policy.status != "published":
        raise HTTPException(
            status_code=400,
            detail="Only published policies can be assigned",
        )

    validate_member(db, organization_id, target_user_id)

    existing = db.scalar(
        select(PolicyAcknowledgement).where(
            PolicyAcknowledgement.policy_id == policy.id,
            PolicyAcknowledgement.user_id == target_user_id,
        )
    )

    if existing:
        return existing

    assignment = PolicyAcknowledgement(
        organization_id=organization_id,
        policy_id=policy.id,
        user_id=target_user_id,
    )
    db.add(assignment)
    db.flush()

    if target_user_id != user_id:
        add_notification(
            db, organization_id, target_user_id,
            "policy_assigned", "Policy assigned to you",
            f"Please review and acknowledge the policy: {policy.title}",
            "policy", str(policy.id),
        )

    record_policy_log(
        db, organization_id, user_id,
        "policy.assigned", "policy", policy.id,
        {"assigned_user_id": str(target_user_id)},
    )

    db.commit()
    db.refresh(assignment)
    return assignment


def list_policy_assignments(db, organization_id, policy_id):
    policy = get_policy_or_404(db, organization_id, policy_id)

    return list(
        db.scalars(
            select(PolicyAcknowledgement)
            .where(
                PolicyAcknowledgement.organization_id == organization_id,
                PolicyAcknowledgement.policy_id == policy.id,
            )
            .order_by(PolicyAcknowledgement.created_at.desc())
        ).all()
    )


def acknowledge_policy(db, organization_id, policy_id, user_id):
    policy = get_policy_or_404(db, organization_id, policy_id)

    if policy.status != "published":
        raise HTTPException(
            status_code=400,
            detail="Only published policies can be acknowledged",
        )

    assignment = db.scalar(
        select(PolicyAcknowledgement).where(
            PolicyAcknowledgement.organization_id == organization_id,
            PolicyAcknowledgement.policy_id == policy.id,
            PolicyAcknowledgement.user_id == user_id,
        )
    )

    if not assignment:
        raise HTTPException(
            status_code=404,
            detail="No assignment found for this user and policy",
        )

    if assignment.acknowledged_at is None:
        assignment.acknowledged_at = datetime.now(timezone.utc)

        record_policy_log(
            db, organization_id, user_id,
            "policy.acknowledged", "policy", policy.id,
            {"acknowledgement_id": str(assignment.id)},
        )

        db.commit()
        db.refresh(assignment)

    return assignment

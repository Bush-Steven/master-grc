import json
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    AuditLog,
    Organization,
    OrganizationMembership,
    User,
)


def record_audit(
    db: Session,
    organization_id: UUID,
    user_id: UUID,
    action: str,
    resource_type: str,
    resource_id: str | None,
    details: dict,
):
    db.add(AuditLog(
        organization_id=organization_id,
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=json.dumps(details),
    ))


def create_organization(
    db: Session,
    user: User,
    name: str,
    slug: str,
) -> Organization:
    organization = Organization(name=name, slug=slug)

    db.add(organization)
    db.flush()

    membership = OrganizationMembership(
        organization_id=organization.id,
        user_id=user.id,
        role="owner",
    )

    db.add(membership)

    record_audit(
        db,
        organization.id,
        user.id,
        "created",
        "organization",
        str(organization.id),
        {"name": name, "slug": slug},
    )

    db.commit()
    db.refresh(organization)

    return organization


def get_organization(
    db: Session,
    organization_id: UUID,
) -> Organization | None:
    return db.scalar(
        select(Organization).where(
            Organization.id == organization_id,
            Organization.is_active.is_(True),
        )
    )


def update_organization(
    db: Session,
    organization: Organization,
    user_id: UUID,
    name: str,
) -> Organization:
    previous_name = organization.name
    organization.name = name

    record_audit(
        db,
        organization.id,
        user_id,
        "updated",
        "organization",
        str(organization.id),
        {"before": {"name": previous_name}, "after": {"name": name}},
    )

    db.commit()
    db.refresh(organization)

    return organization


def list_members(
    db: Session,
    organization_id: UUID,
) -> list[dict]:
    statement = (
        select(
            OrganizationMembership.id,
            User.id.label("user_id"),
            User.email,
            User.full_name,
            OrganizationMembership.role,
            OrganizationMembership.created_at,
        )
        .join(User, User.id == OrganizationMembership.user_id)
        .where(
            OrganizationMembership.organization_id == organization_id,
            User.is_active.is_(True),
        )
        .order_by(OrganizationMembership.created_at.asc())
    )

    return [dict(row._mapping) for row in db.execute(statement).all()]


def change_member_role(
    db: Session,
    organization_id: UUID,
    target_user_id: UUID,
    actor_id: UUID,
    new_role: str,
) -> OrganizationMembership | None:
    membership = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == target_user_id,
        )
    )

    if membership is None:
        return None

    previous_role = membership.role
    membership.role = new_role

    record_audit(
        db,
        organization_id,
        actor_id,
        "updated",
        "organization_membership",
        str(membership.id),
        {
            "target_user_id": str(target_user_id),
            "before": {"role": previous_role},
            "after": {"role": new_role},
        },
    )

    db.commit()
    db.refresh(membership)

    return membership


def remove_member(
    db: Session,
    organization_id: UUID,
    target_user_id: UUID,
    actor_id: UUID,
) -> OrganizationMembership | None:
    membership = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == target_user_id,
        )
    )

    if membership is None:
        return None

    record_audit(
        db,
        organization_id,
        actor_id,
        "deleted",
        "organization_membership",
        str(membership.id),
        {
            "target_user_id": str(target_user_id),
            "role": membership.role,
        },
    )

    db.delete(membership)
    db.commit()

    return membership


def count_owners(db: Session, organization_id: UUID) -> int:
    return db.scalar(
        select(func.count())
        .select_from(OrganizationMembership)
        .where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.role == "owner",
        )
    ) or 0



def list_user_organizations(
    db: Session,
    user_id: UUID,
) -> list[Organization]:
    statement = (
        select(Organization)
        .join(
            OrganizationMembership,
            OrganizationMembership.organization_id == Organization.id,
        )
        .where(
            OrganizationMembership.user_id == user_id,
            Organization.is_active.is_(True),
        )
        .order_by(Organization.created_at.desc())
    )
    return list(db.scalars(statement).all())

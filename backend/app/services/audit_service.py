from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog


def list_audit_logs(
    db: Session,
    organization_id: UUID,
    limit: int = 50,
    offset: int = 0,
    action: str | None = None,
    resource_type: str | None = None,
) -> list[AuditLog]:

    statement = select(AuditLog).where(
        AuditLog.organization_id == organization_id
    )

    if action:
        statement = statement.where(AuditLog.action == action)

    if resource_type:
        statement = statement.where(
            AuditLog.resource_type == resource_type
        )

    statement = (
        statement
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(limit)
        .offset(offset)
    )

    return list(db.scalars(statement).all())


def get_audit_log(
    db: Session,
    organization_id: UUID,
    audit_log_id: UUID,
) -> AuditLog | None:

    statement = select(AuditLog).where(
        AuditLog.id == audit_log_id,
        AuditLog.organization_id == organization_id,
    )

    return db.scalar(statement)

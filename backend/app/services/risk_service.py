import json
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog, Risk
from app.schemas.risk import RiskCreate, RiskUpdate


def create_risk(
    db: Session,
    organization_id: UUID,
    risk_data: RiskCreate,
    user_id: UUID,
) -> Risk:
    risk = Risk(
        organization_id=organization_id,
        **risk_data.model_dump(),
    )

    db.add(risk)
    db.flush()

    audit = AuditLog(
        organization_id=organization_id,
        user_id=user_id,
        action="created",
        resource_type="risk",
        resource_id=str(risk.id),
        details=json.dumps({
            "title": risk.title,
        }),
    )

    db.add(audit)
    db.commit()
    db.refresh(risk)

    return risk


def get_risk(
    db: Session,
    organization_id: UUID,
    risk_id: UUID,
) -> Risk | None:
    statement = select(Risk).where(
        Risk.id == risk_id,
        Risk.organization_id == organization_id,
    )

    return db.scalar(statement)


def list_risks(
    db: Session,
    organization_id: UUID,
) -> list[Risk]:
    statement = (
        select(Risk)
        .where(Risk.organization_id == organization_id)
        .order_by(Risk.created_at.desc())
    )

    return list(db.scalars(statement).all())


def update_risk(
    db: Session,
    risk: Risk,
    risk_data: RiskUpdate,
    user_id: UUID,
) -> Risk:
    changes = risk_data.model_dump(exclude_unset=True)

    previous_values = {
        field: getattr(risk, field)
        for field in changes
    }

    for field, value in changes.items():
        setattr(risk, field, value)

    audit = AuditLog(
        organization_id=risk.organization_id,
        user_id=user_id,
        action="updated",
        resource_type="risk",
        resource_id=str(risk.id),
        details=json.dumps({
            "changed_fields": list(changes.keys()),
            "before": previous_values,
            "after": changes,
        }),
    )

    db.add(audit)
    db.commit()
    db.refresh(risk)

    return risk


def delete_risk(
    db: Session,
    risk: Risk,
    user_id: UUID,
) -> None:
    audit = AuditLog(
        organization_id=risk.organization_id,
        user_id=user_id,
        action="deleted",
        resource_type="risk",
        resource_id=str(risk.id),
        details=json.dumps({
            "title": risk.title,
        }),
    )

    db.add(audit)
    db.delete(risk)
    db.commit()

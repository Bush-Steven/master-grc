from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Control,
    Framework,
    OrganizationControl,
    OrganizationFramework,
)
from app.services.organization_service import record_audit


def list_frameworks(db: Session) -> list[Framework]:
    statement = (
        select(Framework)
        .where(Framework.is_active.is_(True))
        .order_by(Framework.name)
    )
    return list(db.scalars(statement).all())


def list_controls(
    db: Session,
    framework_id: UUID,
) -> list[Control]:
    framework = db.get(Framework, framework_id)

    if not framework or not framework.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Framework not found",
        )

    statement = (
        select(Control)
        .where(Control.framework_id == framework_id)
        .order_by(Control.code)
    )
    return list(db.scalars(statement).all())


def list_organization_frameworks(
    db: Session,
    organization_id: UUID,
) -> list[OrganizationFramework]:
    statement = (
        select(OrganizationFramework)
        .where(OrganizationFramework.organization_id == organization_id)
        .order_by(OrganizationFramework.adopted_at.desc())
    )
    return list(db.scalars(statement).all())


def adopt_framework(
    db: Session,
    organization_id: UUID,
    framework_id: UUID,
    user_id: UUID,
    target_date=None,
) -> OrganizationFramework:
    framework = db.get(Framework, framework_id)

    if not framework or not framework.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active framework not found",
        )

    existing = db.scalar(
        select(OrganizationFramework).where(
            OrganizationFramework.organization_id == organization_id,
            OrganizationFramework.framework_id == framework_id,
        )
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Organization has already adopted this framework",
        )

    try:
        adoption = OrganizationFramework(
            organization_id=organization_id,
            framework_id=framework_id,
            status="active",
            target_date=target_date,
            adopted_by=user_id,
        )
        db.add(adoption)
        db.flush()

        controls = db.scalars(
            select(Control).where(Control.framework_id == framework_id)
        ).all()

        for control in controls:
            db.add(
                OrganizationControl(
                    organization_framework_id=adoption.id,
                    control_id=control.id,
                    status="not_started",
                )
            )

        record_audit(
            db,
            organization_id,
            user_id,
            "framework.adopted",
            "organization_framework",
            str(adoption.id),
            {
                "framework_id": str(framework_id),
                "framework_code": framework.code,
                "framework_name": framework.name,
                "controls_initialized": len(controls),
            },
        )

        db.commit()
        db.refresh(adoption)
        return adoption

    except Exception:
        db.rollback()
        raise


def list_organization_controls(
    db: Session,
    organization_id: UUID,
    organization_framework_id: UUID,
) -> list[OrganizationControl]:
    adoption = db.scalar(
        select(OrganizationFramework).where(
            OrganizationFramework.id == organization_framework_id,
            OrganizationFramework.organization_id == organization_id,
        )
    )

    if not adoption:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization framework not found",
        )

    statement = (
        select(OrganizationControl)
        .where(
            OrganizationControl.organization_framework_id
            == organization_framework_id
        )
        .order_by(OrganizationControl.created_at)
    )
    return list(db.scalars(statement).all())


def update_organization_control(
    db: Session,
    organization_id: UUID,
    organization_framework_id: UUID,
    organization_control_id: UUID,
    user_id: UUID,
    data,
) -> OrganizationControl:
    adoption = db.scalar(
        select(OrganizationFramework).where(
            OrganizationFramework.id == organization_framework_id,
            OrganizationFramework.organization_id == organization_id,
        )
    )

    if not adoption:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization framework not found",
        )

    control = db.scalar(
        select(OrganizationControl).where(
            OrganizationControl.id == organization_control_id,
            OrganizationControl.organization_framework_id
            == organization_framework_id,
        )
    )

    if not control:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization control not found",
        )

    updates = data.model_dump(exclude_unset=True)

    if "owner_user_id" in updates and updates["owner_user_id"] is not None:
        from app.models import OrganizationMembership

        membership = db.scalar(
            select(OrganizationMembership).where(
                OrganizationMembership.organization_id == organization_id,
                OrganizationMembership.user_id == updates["owner_user_id"],
            )
        )

        if not membership:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Control owner must be a member of this organization",
            )

    try:
        for field, value in updates.items():
            setattr(control, field, value)

        record_audit(
            db,
            organization_id,
            user_id,
            "control.updated",
            "organization_control",
            str(control.id),
            updates,
        )

        db.commit()
        db.refresh(control)
        return control

    except Exception:
        db.rollback()
        raise

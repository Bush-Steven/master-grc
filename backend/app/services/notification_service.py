from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Notification, OrganizationMembership


def list_notifications(
    db: Session,
    organization_id: UUID,
    recipient_user_id: UUID,
    unread_only: bool = False,
    limit: int = 50,
    offset: int = 0,
):
    query = db.query(Notification).filter(
        Notification.organization_id == organization_id,
        Notification.recipient_user_id == recipient_user_id,
    )

    if unread_only:
        query = query.filter(Notification.read_at.is_(None))

    return (
        query.order_by(Notification.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


def get_unread_count(
    db: Session,
    organization_id: UUID,
    recipient_user_id: UUID,
) -> int:
    return db.query(func.count(Notification.id)).filter(
        Notification.organization_id == organization_id,
        Notification.recipient_user_id == recipient_user_id,
        Notification.read_at.is_(None),
    ).scalar() or 0


def mark_notification_read(
    db: Session,
    organization_id: UUID,
    recipient_user_id: UUID,
    notification_id: UUID,
):
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.organization_id == organization_id,
        Notification.recipient_user_id == recipient_user_id,
    ).first()

    if notification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found",
        )

    if notification.read_at is None:
        notification.read_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(notification)

    return notification


def mark_all_notifications_read(
    db: Session,
    organization_id: UUID,
    recipient_user_id: UUID,
) -> int:
    notifications = db.query(Notification).filter(
        Notification.organization_id == organization_id,
        Notification.recipient_user_id == recipient_user_id,
        Notification.read_at.is_(None),
    ).all()

    updated_count = len(notifications)

    if updated_count:
        now = datetime.now(timezone.utc)
        for notification in notifications:
            notification.read_at = now
        db.commit()

    return updated_count


def create_notification(
    db: Session,
    organization_id: UUID,
    recipient_user_id: UUID,
    notification_type: str,
    title: str,
    message: str,
    resource_type: str | None = None,
    resource_id: str | None = None,
):
    membership = db.query(OrganizationMembership).filter(
        OrganizationMembership.organization_id == organization_id,
        OrganizationMembership.user_id == recipient_user_id,
    ).first()

    if membership is None:
        raise ValueError("Recipient is not a member of this organization")

    notification = Notification(
        organization_id=organization_id,
        recipient_user_id=recipient_user_id,
        notification_type=notification_type,
        title=title,
        message=message,
        resource_type=resource_type,
        resource_id=resource_id,
    )

    db.add(notification)
    db.commit()
    db.refresh(notification)

    return notification


def add_notification(
    db: Session,
    organization_id: UUID,
    recipient_user_id: UUID,
    notification_type: str,
    title: str,
    message: str,
    resource_type: str | None = None,
    resource_id: str | None = None,
):
    notification = Notification(
        organization_id=organization_id,
        recipient_user_id=recipient_user_id,
        notification_type=notification_type,
        title=title,
        message=message,
        resource_type=resource_type,
        resource_id=resource_id,
    )
    db.add(notification)
    return notification

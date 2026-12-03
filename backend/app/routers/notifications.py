from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.dependencies import get_db, require_roles
from app.schemas.notification import (
    NotificationRead,
    NotificationUnreadCount,
    NotificationMarkAllRead,
)
from app.services.notification_service import (
    list_notifications,
    get_unread_count,
    mark_notification_read,
    mark_all_notifications_read,
)

router = APIRouter(
    prefix="/organizations/{organization_id}/notifications",
    tags=["Notifications"],
)

ALLOWED_ROLES = ("owner", "admin", "auditor", "contributor", "viewer")


@router.get("", response_model=list[NotificationRead])
def get_notifications(
    organization_id: UUID,
    unread_only: bool = False,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    membership=Depends(require_roles(*ALLOWED_ROLES)),
):
    return list_notifications(
        db=db,
        organization_id=organization_id,
        recipient_user_id=membership.user_id,
        unread_only=unread_only,
        limit=limit,
        offset=offset,
    )


@router.get("/unread-count", response_model=NotificationUnreadCount)
def get_notifications_unread_count(
    organization_id: UUID,
    db: Session = Depends(get_db),
    membership=Depends(require_roles(*ALLOWED_ROLES)),
):
    count = get_unread_count(
        db=db,
        organization_id=organization_id,
        recipient_user_id=membership.user_id,
    )
    return {"unread_count": count}


@router.patch("/read-all", response_model=NotificationMarkAllRead)
def read_all_notifications(
    organization_id: UUID,
    db: Session = Depends(get_db),
    membership=Depends(require_roles(*ALLOWED_ROLES)),
):
    count = mark_all_notifications_read(
        db=db,
        organization_id=organization_id,
        recipient_user_id=membership.user_id,
    )
    return {"updated_count": count}


@router.patch("/{notification_id}/read", response_model=NotificationRead)
def read_notification(
    organization_id: UUID,
    notification_id: UUID,
    db: Session = Depends(get_db),
    membership=Depends(require_roles(*ALLOWED_ROLES)),
):
    return mark_notification_read(
        db=db,
        organization_id=organization_id,
        recipient_user_id=membership.user_id,
        notification_id=notification_id,
    )

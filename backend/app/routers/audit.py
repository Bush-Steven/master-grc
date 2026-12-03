from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.dependencies import get_db, require_roles
from app.models import OrganizationMembership
from app.schemas.audit import AuditLogRead
from app.services import audit_service


router = APIRouter(
    prefix="/organizations/{organization_id}/audit-logs",
    tags=["Audit Logs"],
)


@router.get("", response_model=list[AuditLogRead])
def read_audit_logs(
    organization_id: UUID,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    action: str | None = Query(default=None, max_length=100),
    resource_type: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin", "auditor")
    ),
):
    return audit_service.list_audit_logs(
        db,
        organization_id,
        limit,
        offset,
        action,
        resource_type,
    )


@router.get("/{audit_log_id}", response_model=AuditLogRead)
def read_audit_log(
    organization_id: UUID,
    audit_log_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin", "auditor")
    ),
):
    audit_log = audit_service.get_audit_log(
        db,
        organization_id,
        audit_log_id,
    )

    if audit_log is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audit log not found",
        )

    return audit_log

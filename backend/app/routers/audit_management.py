from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.dependencies import get_db, require_roles
from app.models import OrganizationMembership
from app.schemas.audit_management import (
    AuditCreate,
    AuditUpdate,
    AuditRead,
    FindingCreate,
    FindingUpdate,
    FindingRead,
    CorrectiveActionCreate,
    CorrectiveActionUpdate,
    CorrectiveActionRead,
)
from app.services import audit_management_service as service


router = APIRouter(
    prefix="/organizations/{organization_id}",
    tags=["Audit Management"],
)


READ_ROLES = ("owner", "admin", "auditor", "contributor", "viewer")
AUDIT_WRITE_ROLES = ("owner", "admin", "auditor")
FINDING_WRITE_ROLES = ("owner", "admin", "auditor", "contributor")
ACTION_WRITE_ROLES = ("owner", "admin", "contributor", "auditor")


@router.post(
    "/audits",
    response_model=AuditRead,
    status_code=status.HTTP_201_CREATED,
)
def create_audit(
    organization_id: UUID,
    data: AuditCreate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*AUDIT_WRITE_ROLES)),
):
    return service.create_audit(db, organization_id, membership.user_id, data)


@router.get("/audits", response_model=list[AuditRead])
def list_audits(
    organization_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*READ_ROLES)),
):
    return service.list_audits(db, organization_id)


@router.get("/audits/{audit_id}", response_model=AuditRead)
def get_audit(
    organization_id: UUID,
    audit_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*READ_ROLES)),
):
    return service.get_audit(db, organization_id, audit_id)


@router.patch("/audits/{audit_id}", response_model=AuditRead)
def update_audit(
    organization_id: UUID,
    audit_id: UUID,
    data: AuditUpdate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*AUDIT_WRITE_ROLES)),
):
    return service.update_audit(
        db, organization_id, audit_id, membership.user_id, data
    )


@router.post(
    "/audits/{audit_id}/findings",
    response_model=FindingRead,
    status_code=status.HTTP_201_CREATED,
)
def create_finding(
    organization_id: UUID,
    audit_id: UUID,
    data: FindingCreate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*FINDING_WRITE_ROLES)),
):
    return service.create_finding(
        db, organization_id, audit_id, membership.user_id, data
    )


@router.get(
    "/audits/{audit_id}/findings",
    response_model=list[FindingRead],
)
def list_findings(
    organization_id: UUID,
    audit_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*READ_ROLES)),
):
    return service.list_findings(db, organization_id, audit_id)


@router.patch(
    "/findings/{finding_id}",
    response_model=FindingRead,
)
def update_finding(
    organization_id: UUID,
    finding_id: UUID,
    data: FindingUpdate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*FINDING_WRITE_ROLES)),
):
    return service.update_finding(
        db, organization_id, finding_id, membership.user_id, data
    )


@router.post(
    "/findings/{finding_id}/corrective-actions",
    response_model=CorrectiveActionRead,
    status_code=status.HTTP_201_CREATED,
)
def create_corrective_action(
    organization_id: UUID,
    finding_id: UUID,
    data: CorrectiveActionCreate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*ACTION_WRITE_ROLES)),
):
    return service.create_corrective_action(
        db, organization_id, finding_id, membership.user_id, data
    )


@router.get(
    "/findings/{finding_id}/corrective-actions",
    response_model=list[CorrectiveActionRead],
)
def list_corrective_actions(
    organization_id: UUID,
    finding_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*READ_ROLES)),
):
    return service.list_corrective_actions(db, organization_id, finding_id)


@router.patch(
    "/corrective-actions/{action_id}",
    response_model=CorrectiveActionRead,
)
def update_corrective_action(
    organization_id: UUID,
    action_id: UUID,
    data: CorrectiveActionUpdate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*ACTION_WRITE_ROLES)),
):
    return service.update_corrective_action(
        db, organization_id, action_id, membership.user_id, data
    )

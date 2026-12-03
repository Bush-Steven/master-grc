from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.dependencies import get_db, require_roles
from app.models import OrganizationMembership
from app.schemas.policy import (
    PolicyCreate,
    PolicyUpdate,
    PolicyStatusUpdate,
    PolicyRead,
    PolicyVersionRead,
    PolicyAssignmentCreate,
    PolicyAcknowledgementRead,
)
from app.services import policy_service


router = APIRouter(tags=["Policies"])


READ_ROLES = ("owner", "admin", "auditor", "contributor", "viewer")
WRITE_ROLES = ("owner", "admin")
MEMBER_ROLES = ("owner", "admin", "auditor", "contributor", "viewer")


@router.post(
    "/organizations/{organization_id}/policies",
    response_model=PolicyRead,
    status_code=status.HTTP_201_CREATED,
)
def create_policy(
    organization_id: UUID,
    data: PolicyCreate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*WRITE_ROLES)),
):
    return policy_service.create_policy(
        db, organization_id, membership.user_id, data
    )


@router.get(
    "/organizations/{organization_id}/policies",
    response_model=list[PolicyRead],
)
def list_policies(
    organization_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*READ_ROLES)),
):
    return policy_service.list_policies(db, organization_id)


@router.get(
    "/organizations/{organization_id}/policies/{policy_id}",
    response_model=PolicyRead,
)
def get_policy(
    organization_id: UUID,
    policy_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*READ_ROLES)),
):
    return policy_service.get_policy(db, organization_id, policy_id)


@router.patch(
    "/organizations/{organization_id}/policies/{policy_id}",
    response_model=PolicyRead,
)
def update_policy(
    organization_id: UUID,
    policy_id: UUID,
    data: PolicyUpdate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*WRITE_ROLES)),
):
    return policy_service.update_policy(
        db, organization_id, policy_id, membership.user_id, data
    )


@router.patch(
    "/organizations/{organization_id}/policies/{policy_id}/status",
    response_model=PolicyRead,
)
def update_policy_status(
    organization_id: UUID,
    policy_id: UUID,
    data: PolicyStatusUpdate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*WRITE_ROLES)),
):
    return policy_service.update_policy_status(
        db, organization_id, policy_id, membership.user_id, data.status
    )


@router.get(
    "/organizations/{organization_id}/policies/{policy_id}/versions",
    response_model=list[PolicyVersionRead],
)
def list_policy_versions(
    organization_id: UUID,
    policy_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*READ_ROLES)),
):
    return policy_service.list_policy_versions(db, organization_id, policy_id)


@router.post(
    "/organizations/{organization_id}/policies/{policy_id}/assignments",
    response_model=PolicyAcknowledgementRead,
    status_code=status.HTTP_201_CREATED,
)
def assign_policy(
    organization_id: UUID,
    policy_id: UUID,
    data: PolicyAssignmentCreate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*WRITE_ROLES)),
):
    return policy_service.assign_policy(
        db, organization_id, policy_id, membership.user_id, data.user_id
    )


@router.get(
    "/organizations/{organization_id}/policies/{policy_id}/assignments",
    response_model=list[PolicyAcknowledgementRead],
)
def list_policy_assignments(
    organization_id: UUID,
    policy_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*READ_ROLES)),
):
    return policy_service.list_policy_assignments(
        db, organization_id, policy_id
    )


@router.post(
    "/organizations/{organization_id}/policies/{policy_id}/acknowledge",
    response_model=PolicyAcknowledgementRead,
)
def acknowledge_policy(
    organization_id: UUID,
    policy_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(require_roles(*MEMBER_ROLES)),
):
    return policy_service.acknowledge_policy(
        db, organization_id, policy_id, membership.user_id
    )

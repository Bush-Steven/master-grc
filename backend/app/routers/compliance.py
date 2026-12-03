from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.dependencies import get_db, require_roles
from app.models import OrganizationMembership
from app.schemas.compliance import (
    ControlRead,
    FrameworkAdoptionCreate,
    FrameworkRead,
    OrganizationControlRead,
    OrganizationControlUpdate,
    OrganizationFrameworkRead,
)
from app.services import compliance_service


router = APIRouter(
    prefix="/compliance",
    tags=["Compliance Management"],
)


@router.get("/frameworks", response_model=list[FrameworkRead])
def read_frameworks(
    db: Session = Depends(get_db),
):
    return compliance_service.list_frameworks(db)


@router.get(
    "/frameworks/{framework_id}/controls",
    response_model=list[ControlRead],
)
def read_framework_controls(
    framework_id: UUID,
    db: Session = Depends(get_db),
):
    return compliance_service.list_controls(db, framework_id)


@router.get(
    "/organizations/{organization_id}/frameworks",
    response_model=list[OrganizationFrameworkRead],
)
def read_organization_frameworks(
    organization_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin", "auditor", "contributor", "viewer")
    ),
):
    return compliance_service.list_organization_frameworks(
        db, organization_id
    )


@router.post(
    "/organizations/{organization_id}/frameworks",
    response_model=OrganizationFrameworkRead,
    status_code=201,
)
def adopt_organization_framework(
    organization_id: UUID,
    data: FrameworkAdoptionCreate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin")
    ),
):
    return compliance_service.adopt_framework(
        db=db,
        organization_id=organization_id,
        framework_id=data.framework_id,
        user_id=membership.user_id,
        target_date=data.target_date,
    )


@router.get(
    "/organizations/{organization_id}/frameworks/"
    "{organization_framework_id}/controls",
    response_model=list[OrganizationControlRead],
)
def read_organization_controls(
    organization_id: UUID,
    organization_framework_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin", "auditor", "contributor", "viewer")
    ),
):
    return compliance_service.list_organization_controls(
        db, organization_id, organization_framework_id
    )


@router.patch(
    "/organizations/{organization_id}/frameworks/"
    "{organization_framework_id}/controls/{organization_control_id}",
    response_model=OrganizationControlRead,
)
def update_organization_control(
    organization_id: UUID,
    organization_framework_id: UUID,
    organization_control_id: UUID,
    data: OrganizationControlUpdate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin", "contributor")
    ),
):
    return compliance_service.update_organization_control(
        db=db,
        organization_id=organization_id,
        organization_framework_id=organization_framework_id,
        organization_control_id=organization_control_id,
        user_id=membership.user_id,
        data=data,
    )

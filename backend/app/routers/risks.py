from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.dependencies import get_db, require_roles
from app.models import OrganizationMembership
from app.schemas.risk import RiskCreate, RiskRead, RiskUpdate
from app.services import risk_service


router = APIRouter(
    prefix="/organizations/{organization_id}/risks",
    tags=["Risk Management"],
)


# View all risks in an organization.
@router.get("", response_model=list[RiskRead])
def read_risks(
    organization_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin", "auditor", "contributor", "viewer")
    ),
):
    return risk_service.list_risks(db, organization_id)


# Create a risk.
@router.post(
    "",
    response_model=RiskRead,
    status_code=status.HTTP_201_CREATED,
)
def create_new_risk(
    organization_id: UUID,
    risk_data: RiskCreate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin", "contributor")
    ),
):
    return risk_service.create_risk(
        db,
        organization_id,
        risk_data,
        membership.user_id,
    )


# View one risk.
@router.get("/{risk_id}", response_model=RiskRead)
def read_risk(
    organization_id: UUID,
    risk_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin", "auditor", "contributor", "viewer")
    ),
):
    risk = risk_service.get_risk(
        db,
        organization_id,
        risk_id,
    )

    if risk is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Risk not found",
        )

    return risk


# Update a risk.
@router.patch("/{risk_id}", response_model=RiskRead)
def update_existing_risk(
    organization_id: UUID,
    risk_id: UUID,
    risk_data: RiskUpdate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin", "contributor")
    ),
):
    risk = risk_service.get_risk(
        db,
        organization_id,
        risk_id,
    )

    if risk is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Risk not found",
        )

    return risk_service.update_risk(
        db,
        risk,
        risk_data,
        membership.user_id,
    )


# Delete a risk.
@router.delete("/{risk_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_existing_risk(
    organization_id: UUID,
    risk_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin")
    ),
):
    risk = risk_service.get_risk(
        db,
        organization_id,
        risk_id,
    )

    if risk is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Risk not found",
        )

    risk_service.delete_risk(
        db,
        risk,
        membership.user_id,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)

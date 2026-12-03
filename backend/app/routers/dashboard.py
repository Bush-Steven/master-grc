from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.dependencies import get_db, require_roles
from app.models import OrganizationMembership
from app.schemas.dashboard import DashboardRead
from app.services.dashboard_service import get_dashboard


router = APIRouter(
    prefix="/organizations/{organization_id}/dashboard",
    tags=["Dashboard & Reporting"],
)


@router.get("", response_model=DashboardRead)
def read_organization_dashboard(
    organization_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin", "auditor", "contributor", "viewer")
    ),
):
    return get_dashboard(db, organization_id)

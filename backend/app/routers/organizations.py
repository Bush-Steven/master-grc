from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.dependencies import (
    get_current_user,
    get_db,
    require_roles,
)
from app.models import Organization, OrganizationMembership, User
from app.schemas.organization import (
    MemberRoleUpdate,
    OrganizationCreate,
    OrganizationMemberRead,
    OrganizationRead,
    OrganizationUpdate,
)
from app.services import organization_service


router = APIRouter(
    prefix="/organizations",
    tags=["Organization Management"],
)


@router.post("", response_model=OrganizationRead, status_code=201)
def create_new_organization(
    data: OrganizationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        existing = db.scalar(
            select(Organization).where(Organization.slug == data.slug)
        )
        if existing:
            raise HTTPException(
                status_code=409,
                detail="Organization slug already exists",
            )

        return organization_service.create_organization(
            db, user, data.name, data.slug
        )
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Organization slug already exists",
        )


@router.get("", response_model=list[OrganizationRead])
def read_user_organizations(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return organization_service.list_user_organizations(db, user.id)


@router.get("/{organization_id}", response_model=OrganizationRead)
def read_organization(
    organization_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin", "auditor", "contributor", "viewer")
    ),
):
    organization = organization_service.get_organization(
        db, organization_id
    )

    if organization is None:
        raise HTTPException(status_code=404, detail="Organization not found")

    return organization


@router.patch("/{organization_id}", response_model=OrganizationRead)
def update_existing_organization(
    organization_id: UUID,
    data: OrganizationUpdate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin")
    ),
):
    organization = organization_service.get_organization(
        db, organization_id
    )

    if organization is None:
        raise HTTPException(status_code=404, detail="Organization not found")

    return organization_service.update_organization(
        db, organization, membership.user_id, data.name
    )


@router.get(
    "/{organization_id}/members",
    response_model=list[OrganizationMemberRead],
)
def read_organization_members(
    organization_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin", "auditor")
    ),
):
    return organization_service.list_members(db, organization_id)


@router.patch("/{organization_id}/members/{target_user_id}")
def update_member_role(
    organization_id: UUID,
    target_user_id: UUID,
    data: MemberRoleUpdate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin")
    ),
):
    target = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == target_user_id,
        )
    )

    if target is None:
        raise HTTPException(status_code=404, detail="Member not found")

    if membership.role != "owner":
        if target.role == "owner" or data.role == "owner":
            raise HTTPException(
                status_code=403,
                detail="Only an owner can change owner permissions",
            )

    if target.role == "owner" and data.role != "owner":
        if organization_service.count_owners(db, organization_id) <= 1:
            raise HTTPException(
                status_code=409,
                detail="Cannot demote the last organization owner",
            )

    result = organization_service.change_member_role(
        db,
        organization_id,
        target_user_id,
        membership.user_id,
        data.role,
    )

    return {
        "message": "Member role updated",
        "user_id": str(target_user_id),
        "role": result.role,
    }


@router.delete(
    "/{organization_id}/members/{target_user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_organization_member(
    organization_id: UUID,
    target_user_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(
        require_roles("owner", "admin")
    ),
):
    target = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == target_user_id,
        )
    )

    if target is None:
        raise HTTPException(status_code=404, detail="Member not found")

    if target.role == "owner":
        if membership.role != "owner":
            raise HTTPException(
                status_code=403,
                detail="Only an owner can remove another owner",
            )

        if organization_service.count_owners(db, organization_id) <= 1:
            raise HTTPException(
                status_code=409,
                detail="Cannot remove the last organization owner",
            )

    organization_service.remove_member(
        db,
        organization_id,
        target_user_id,
        membership.user_id,
    )

    return None

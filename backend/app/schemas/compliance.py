from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from typing import Literal


class FrameworkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    version: str
    description: str | None
    is_active: bool
    created_at: datetime


class ControlRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    framework_id: UUID
    code: str
    title: str
    description: str
    guidance: str | None
    category: str | None
    created_at: datetime


class FrameworkAdoptionCreate(BaseModel):
    framework_id: UUID
    target_date: datetime | None = None


class OrganizationFrameworkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    framework_id: UUID
    status: str
    target_date: datetime | None
    adopted_by: UUID | None
    adopted_at: datetime


class OrganizationControlUpdate(BaseModel):
    status: Literal[
        "not_started",
        "in_progress",
        "implemented",
        "not_applicable",
    ]
    owner_user_id: UUID | None = None
    implementation_notes: str | None = Field(default=None, max_length=10000)


class OrganizationControlRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_framework_id: UUID
    control_id: UUID
    status: str
    owner_user_id: UUID | None
    implementation_notes: str | None
    created_at: datetime
    updated_at: datetime

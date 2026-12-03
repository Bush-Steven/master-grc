from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


PolicyStatus = Literal[
    "draft",
    "in_review",
    "approved",
    "published",
    "archived",
]


class PolicyCreate(BaseModel):
    title: str = Field(min_length=2, max_length=250)
    description: str | None = None
    category: str = Field(default="general", min_length=2, max_length=100)
    content: str = Field(min_length=2)
    owner_user_id: UUID | None = None
    review_date: datetime | None = None


class PolicyUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=250)
    description: str | None = None
    category: str | None = Field(default=None, min_length=2, max_length=100)
    content: str | None = Field(default=None, min_length=2)
    owner_user_id: UUID | None = None
    review_date: datetime | None = None
    change_summary: str | None = None


class PolicyStatusUpdate(BaseModel):
    status: PolicyStatus


class PolicyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    title: str
    description: str | None
    category: str
    content: str
    status: str
    current_version: int
    owner_user_id: UUID | None
    created_by: UUID | None
    approved_by: UUID | None
    approved_at: datetime | None
    published_at: datetime | None
    review_date: datetime | None
    created_at: datetime
    updated_at: datetime


class PolicyVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    policy_id: UUID
    version_number: int
    title: str
    content: str
    change_summary: str | None
    created_by: UUID | None
    created_at: datetime


class PolicyAssignmentCreate(BaseModel):
    user_id: UUID


class PolicyAcknowledgementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    policy_id: UUID
    user_id: UUID
    acknowledged_at: datetime | None
    created_at: datetime

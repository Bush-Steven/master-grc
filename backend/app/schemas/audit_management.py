from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


AuditStatus = Literal["planned", "in_progress", "completed", "cancelled"]
FindingSeverity = Literal["low", "medium", "high", "critical"]
FindingStatus = Literal["open", "in_progress", "resolved", "accepted", "closed"]
ActionPriority = Literal["low", "medium", "high", "critical"]
ActionStatus = Literal["open", "in_progress", "completed", "verified", "cancelled"]


class AuditCreate(BaseModel):
    title: str = Field(min_length=2, max_length=250)
    description: str | None = None
    audit_type: str = Field(default="internal", min_length=2, max_length=50)
    scope: str | None = None
    lead_auditor_id: UUID | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None


class AuditUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=250)
    description: str | None = None
    audit_type: str | None = Field(default=None, min_length=2, max_length=50)
    scope: str | None = None
    lead_auditor_id: UUID | None = None
    status: AuditStatus | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None


class AuditRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    title: str
    description: str | None
    audit_type: str
    scope: str | None
    status: str
    lead_auditor_id: UUID | None
    created_by: UUID | None
    start_date: datetime | None
    end_date: datetime | None
    created_at: datetime
    updated_at: datetime


class FindingCreate(BaseModel):
    title: str = Field(min_length=2, max_length=250)
    description: str = Field(min_length=2)
    severity: FindingSeverity = "medium"
    recommendation: str | None = None
    assessment_item_id: UUID | None = None
    organization_control_id: UUID | None = None
    assigned_to_user_id: UUID | None = None
    due_date: datetime | None = None


class FindingUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=250)
    description: str | None = None
    severity: FindingSeverity | None = None
    status: FindingStatus | None = None
    recommendation: str | None = None
    assessment_item_id: UUID | None = None
    organization_control_id: UUID | None = None
    assigned_to_user_id: UUID | None = None
    due_date: datetime | None = None


class FindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    audit_id: UUID
    assessment_item_id: UUID | None
    organization_control_id: UUID | None
    title: str
    description: str
    severity: str
    status: str
    recommendation: str | None
    assigned_to_user_id: UUID | None
    created_by: UUID | None
    identified_at: datetime
    due_date: datetime | None
    created_at: datetime
    updated_at: datetime


class CorrectiveActionCreate(BaseModel):
    title: str = Field(min_length=2, max_length=250)
    description: str = Field(min_length=2)
    priority: ActionPriority = "medium"
    owner_user_id: UUID | None = None
    due_date: datetime | None = None


class CorrectiveActionUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=250)
    description: str | None = None
    priority: ActionPriority | None = None
    status: ActionStatus | None = None
    owner_user_id: UUID | None = None
    due_date: datetime | None = None
    verification_notes: str | None = None


class CorrectiveActionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    finding_id: UUID
    title: str
    description: str
    priority: str
    status: str
    owner_user_id: UUID | None
    created_by: UUID | None
    due_date: datetime | None
    completed_at: datetime | None
    verification_notes: str | None
    created_at: datetime
    updated_at: datetime

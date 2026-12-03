from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


AssessmentStatus = Literal["draft", "in_progress", "completed"]
AssessmentResult = Literal[
    "not_tested",
    "compliant",
    "partially_compliant",
    "non_compliant",
]


class AssessmentCreate(BaseModel):
    organization_framework_id: UUID
    title: str = Field(min_length=2, max_length=250)
    description: str | None = None


class AssessmentStatusUpdate(BaseModel):
    status: AssessmentStatus


class AssessmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    organization_framework_id: UUID
    title: str
    description: str | None
    status: str
    assessor_user_id: UUID | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class AssessmentItemResultUpdate(BaseModel):
    result: AssessmentResult
    findings: str | None = None


class AssessmentItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    assessment_id: UUID
    organization_control_id: UUID
    result: str
    findings: str | None
    tested_by: UUID | None
    tested_at: datetime | None
    created_at: datetime
    updated_at: datetime


class EvidenceCreate(BaseModel):
    file_name: str = Field(min_length=1, max_length=255)
    storage_key: str = Field(min_length=1, max_length=500)
    content_type: str | None = Field(default=None, max_length=150)
    file_size_bytes: int = Field(ge=0)
    checksum_sha256: str | None = Field(
        default=None, min_length=64, max_length=64
    )
    description: str | None = None


class EvidenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    assessment_item_id: UUID
    uploaded_by: UUID | None
    file_name: str
    content_type: str | None
    file_size_bytes: int
    checksum_sha256: str | None
    description: str | None
    created_at: datetime

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RiskCreate(BaseModel):
    title: str = Field(min_length=3, max_length=250)
    description: str
    likelihood: int = Field(ge=1, le=5)
    impact: int = Field(ge=1, le=5)
    status: str = Field(default="identified", max_length=50)
    owner: str | None = Field(default=None, max_length=200)

    model_config = ConfigDict(extra="forbid")


class RiskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=250)
    description: str | None = None
    likelihood: int | None = Field(default=None, ge=1, le=5)
    impact: int | None = Field(default=None, ge=1, le=5)
    status: str | None = Field(default=None, max_length=50)
    owner: str | None = Field(default=None, max_length=200)

    model_config = ConfigDict(extra="forbid")


class RiskRead(BaseModel):
    id: UUID
    organization_id: UUID
    title: str
    description: str
    likelihood: int
    impact: int
    risk_score: int
    risk_level: str
    status: str
    owner: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

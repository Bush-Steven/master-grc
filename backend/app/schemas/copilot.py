from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):
    title: str = Field(default="New AI conversation", min_length=1, max_length=250)

    model_config = ConfigDict(extra="forbid")


class ConversationRead(BaseModel):
    id: UUID
    organization_id: UUID
    created_by: UUID
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CopilotChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)

    model_config = ConfigDict(extra="forbid")


class AIMessageRead(BaseModel):
    id: UUID
    conversation_id: UUID
    organization_id: UUID
    role: str
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CopilotChatResponse(BaseModel):
    conversation_id: UUID
    message: AIMessageRead
    model: str


class ActionProposalCreate(BaseModel):
    conversation_id: UUID
    action_type: str = Field(default="create_corrective_action")
    payload: dict
    rationale: str = Field(min_length=5, max_length=5000)

    model_config = ConfigDict(extra="forbid")


class ActionProposalDecision(BaseModel):
    review_notes: str | None = Field(default=None, max_length=5000)

    model_config = ConfigDict(extra="forbid")


class ActionProposalRead(BaseModel):
    id: UUID
    organization_id: UUID
    conversation_id: UUID
    requested_by: UUID
    reviewed_by: UUID | None
    action_type: str
    payload: dict
    rationale: str
    status: str
    review_notes: str | None
    execution_result: dict | None
    reviewed_at: datetime | None
    executed_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

"""Workflow API schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, model_validator


class WorkflowStepCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    input_payload: dict[str, Any] = Field(default_factory=dict)
    depends_on: list[int] = Field(default_factory=list)


class WorkflowCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    steps: list[WorkflowStepCreate] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def validate_dependencies(self):
        count = len(self.steps)
        for index, step in enumerate(self.steps):
            if len(set(step.depends_on)) != len(step.depends_on):
                raise ValueError(f"Step {index} contains duplicate dependencies")
            if any(dep < 0 or dep >= index for dep in step.depends_on):
                raise ValueError(
                    f"Step {index} dependencies must reference earlier steps only"
                )
        return self


class WorkflowStepResponse(BaseModel):
    id: str
    position: int
    name: str
    depends_on: list[int]
    status: str
    input_payload: dict[str, Any]
    output_payload: dict[str, Any] | None = None
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}


class WorkflowResponse(BaseModel):
    id: str
    name: str
    description: str | None = None
    status: str
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    steps: list[WorkflowStepResponse]

    model_config = {"from_attributes": True}


class AuditEventResponse(BaseModel):
    id: str
    action: str
    entity_type: str
    entity_id: str
    details: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class EventRow(BaseModel):
    model_config = ConfigDict(extra="allow")

    name: str
    email: str
    registration_id: str = Field(alias="registrationId")
    attachments: dict[str, str] = Field(default_factory=dict)


class Event(BaseModel):
    id: str
    title: str
    cols: dict[str, str] = Field(default_factory=dict)
    rows: list[EventRow] = Field([])


class EventResponse(BaseModel):
    events: list[Event] = Field([])
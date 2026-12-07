from pydantic import BaseModel, ConfigDict, Field


class EventTestStatus(BaseModel):
    column_id: str = Field(alias="colId")
    value: str
    attachment: str | None = None

class EventRow(BaseModel):
    name: str
    email: str
    registration_id: str = Field(alias="registrationId")
    statuses: list[EventTestStatus] = Field([])

class Event(BaseModel):
    id: str
    title: str
    cols: dict[str, str] = Field(default_factory=dict)
    rows: list[EventRow] = Field([])


class EventResponse(BaseModel):
    events: list[Event] = Field([])
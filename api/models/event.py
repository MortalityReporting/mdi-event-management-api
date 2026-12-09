from pydantic import BaseModel, ConfigDict, Field


class EventTestStatus(BaseModel):
    model_config = ConfigDict(
        validate_by_name=True,
        validate_by_alias=True,
    )

    column_id: str = Field(
        serialization_alias="colId",
        validation_alias="colId")
    value: str
    attachment: str | None = None

class EventRow(BaseModel):
    model_config = ConfigDict(
        validate_by_name=True,
        validate_by_alias=True,
    )

    name: str
    email: str
    user_id: str = Field(
        serialization_alias="userId",
        validation_alias="userId")
    registration_id: str = Field(
        serialization_alias="registrationId",
        validation_alias="registrationId")
    statuses: list[EventTestStatus] = Field([])


class Event(BaseModel):
    id: str
    title: str
    cols: dict[str, str] = Field(default_factory=dict)
    rows: list[EventRow] = Field([])


class EventResponse(BaseModel):
    events: list[Event] = Field([])

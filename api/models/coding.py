from pydantic import BaseModel, ConfigDict, Field


class Coding(BaseModel):
    model_config = ConfigDict(
        extra="allow",
        populate_by_name=True,
    )

    system: str | None = None
    version: str | None = None
    code: str | None = None
    display: str | None = None
    user_selected: bool | None = Field(
        default=None,
        alias="userSelected",
    )

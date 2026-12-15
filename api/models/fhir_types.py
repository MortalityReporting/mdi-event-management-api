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


class CodeableConcept(BaseModel):
    model_config = ConfigDict(
        extra="allow",
        populate_by_name=True,
    )

    coding: list[Coding] = Field([])
    text: str | None = None


class Identifier(BaseModel):
    model_config = ConfigDict(
        extra="allow",
        populate_by_name=True,
    )

    use: str | None = None
    type: CodeableConcept | None = None
    system: str | None = None
    value: str | None = None

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from api.models.coding import Coding
from api.models.fhir_resource import FhirResource


class QuestionnaireItem(BaseModel):
    model_config = ConfigDict(
        extra="allow",
        populate_by_name=True,
    )

    link_id: str = Field(alias="linkId")
    text: str | None = None
    type: str | None = None
    code: list[Coding] = Field([])
    answer_value_set: str | None = Field(
        default=None,
        alias="answerValueSet",
    )
    extension: list[dict[str, Any]] = Field([])
    item: list["QuestionnaireItem"] = Field([])


class Questionnaire(FhirResource):
    name: str | None = None
    title: str
    status: str | None = None
    subject_type: list[str] = Field(
        default_factory=list,
        alias="subjectType",
    )
    item: list[QuestionnaireItem] = Field(default_factory=list)

from pydantic import BaseModel, ConfigDict, Field

from api.models.fhir_resource import FhirResource
from api.models.fhir_types import Coding


class Reference(BaseModel):
    model_config = ConfigDict(
        extra="allow",
        populate_by_name=True,
    )

    reference: str | None = None
    type: str | None = None
    display: str | None = None


class QuestionnaireResponseAnswer(BaseModel):
    model_config = ConfigDict(
        extra="allow",
        populate_by_name=True,
    )

    value_coding: Coding | None = Field(
        default=None,
        alias="valueCoding",
    )


class Attachment(BaseModel):
    model_config = ConfigDict(
        extra="allow",
        populate_by_name=True,
    )

    url: str | None = None


class QuestionnaireResponseExtension(BaseModel):
    model_config = ConfigDict(
        extra="allow",
        populate_by_name=True,
    )

    url: str | None = None
    value_attachment: Attachment | None = Field(
        default=None,
        alias="valueAttachment",
    )


class QuestionnaireResponseItem(BaseModel):
    model_config = ConfigDict(
        extra="allow",
        populate_by_name=True,
    )

    link_id: str = Field(alias="linkId")
    answer: list[QuestionnaireResponseAnswer] = Field([])
    item: list["QuestionnaireResponseItem"] = Field([])
    extension: list[QuestionnaireResponseExtension] = Field([])


class QuestionnaireResponse(FhirResource):
    questionnaire: str
    subject: Reference | None = None
    item: list[QuestionnaireResponseItem] = Field([])

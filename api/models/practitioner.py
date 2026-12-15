from pydantic import BaseModel, ConfigDict

from api.models.fhir_resource import FhirResource
from api.models.fhir_types import Identifier


class HumanName(BaseModel):
    model_config = ConfigDict(
        extra="allow",
        populate_by_name=True,
    )

    text: str | None = None
    family: str | None = None
    given: list[str] = []


class ContactPoint(BaseModel):
    model_config = ConfigDict(
        extra="allow",
        populate_by_name=True,
    )

    system: str | None = None
    value: str | None = None
    use: str | None = None


class Practitioner(FhirResource):
    identifier: list[Identifier] = []
    name: list[HumanName] = []
    telecom: list[ContactPoint] = []

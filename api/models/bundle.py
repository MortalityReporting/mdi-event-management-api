from pydantic import BaseModel, ConfigDict, Field

from api.models.fhir_resource import FhirResource


class BundleEntry(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)
    resource: FhirResource | None = None

class Bundle(FhirResource):
    type: str = Field(alias="type")
    entry: list[BundleEntry] = Field([])

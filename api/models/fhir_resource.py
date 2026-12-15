from pydantic import BaseModel, ConfigDict, Field


class FhirResource(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    resource_type: str = Field(alias="resourceType")
    id: str | None = None
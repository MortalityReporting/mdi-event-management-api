from functools import lru_cache
from typing import TypeVar

import requests
from requests.auth import HTTPBasicAuth

from api.models.bundle import Bundle
from api.models.fhir_resource import FhirResource
from api.utils.settings import get_settings

T = TypeVar("T", bound=FhirResource)

class FhirClient:
    server_base: str

    def __init__(self):
        settings = get_settings()
        basic_auth_str = settings.raven_fhir_server_basic_auth.split(":")
        self.server_base = settings.raven_fhir_server
        self.session = requests.Session()
        self.session.auth = HTTPBasicAuth(basic_auth_str[0], basic_auth_str[1])
        self.session.headers.update({"Content-type": "application/fhir+json"})

    def create_resource(self, resource_type: str, resource: FhirResource):
        response = self.session.post(
            f"{self.server_base}/{resource_type}", json=resource
        ).json()
        return response

    # def updateResource(self, resource_type: str, id: str, resource: FhirResource):
    #     return {}

    # def readResource(self, resource_type: str, id: str):
    #     return {}

    def search_resource(self, resource_type: str) -> Bundle:
        response = self.session.get(
                f"{self.server_base}/{resource_type}"
            )
        response.raise_for_status()

        return Bundle.model_validate(response.json())

    # Takes a list of FhirResource objects and types them.
    # e.g. fhirclient.base_resource_to_type(resource_list, Questionnaire)
    @staticmethod
    def base_resource_to_type(
        resources: list[FhirResource],
        model: type[T],
        ) -> list[T]:
        return [
            model.model_validate(
                resource.model_dump(by_alias=True)
            )
            for resource in resources
        ]

    @staticmethod
    def flatten_bundle(bundle: Bundle) -> list[FhirResource]:
        return [
            entry.resource
            for entry in bundle.entry
            if entry.resource is not None
        ]

@lru_cache
def get_fhir_client() -> FhirClient:
    return FhirClient()

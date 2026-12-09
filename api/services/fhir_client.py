from functools import lru_cache
from typing import TypeVar

import requests
from requests.auth import HTTPBasicAuth

from api.models.bundle import Bundle
from api.models.fhir_resource import FhirResource
from api.models.practitioner import Practitioner
from api.utils.settings import get_settings

T = TypeVar("T", bound=FhirResource)

RAVEN_IDENTIFIER_SYSTEM = (
    "https://heat.icl.gtri.org/hapi-fhir-public/fhir/CodeSystem/624454"
)
RAVEN_USER_IDENTIFIER_CODE = "raven-user"


class PractitionerNotFoundError(Exception):
    pass


class AmbiguousPractitionerError(Exception):
    pass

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

    def search_resource(self,
                        resource_type: str,
                        query_params: dict[str, str] | None = None) -> Bundle:
        response = self.session.get(
                f"{self.server_base}/{resource_type}",
                params=query_params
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

    def get_practitioner_by_email(self, email: str) -> Practitioner:
        search_result = self.search_resource("Practitioner", {
            "telecom": email,
        })
        practitioners = self.base_resource_to_type(
            self.flatten_bundle(search_result),
            Practitioner,
        )

        if not practitioners:
            raise PractitionerNotFoundError(
                "No Practitioner matched the authenticated email"
            )

        if len(practitioners) > 1:
            raise AmbiguousPractitionerError(
                "Multiple Practitioners matched the authenticated email"
            )

        return practitioners[0]

    @staticmethod
    def get_raven_user_id(practitioner: Practitioner) -> str | None:
        for identifier in practitioner.identifier:
            if identifier.value is None or identifier.type is None:
                continue

            if any(
                coding.system == RAVEN_IDENTIFIER_SYSTEM
                and coding.code == RAVEN_USER_IDENTIFIER_CODE
                for coding in identifier.type.coding
            ):
                return identifier.value

        return None

@lru_cache
def get_fhir_client() -> FhirClient:
    return FhirClient()

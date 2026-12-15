from unittest.mock import Mock

import requests

from api.models.bundle import Bundle
from api.models.fhir_resource import FhirResource
from api.services.fhir_client import FhirClient, get_fhir_client


def test_fhir_client_uses_configured_session():
    client = FhirClient()

    assert client.server_base == "https://fhir.example.test"
    assert isinstance(client.session, requests.Session)
    assert client.session.auth.username == "client"
    assert client.session.auth.password == "secret"
    assert client.session.headers["Content-type"] == "application/fhir+json"


def test_get_fhir_client_is_cached():
    assert get_fhir_client() is get_fhir_client()


def test_flatten_bundle_returns_resources_and_skips_empty_entries():
    bundle = Bundle.model_validate(
        {
            "resourceType": "Bundle",
            "type": "searchset",
            "entry": [
                {"resource": {"resourceType": "Questionnaire", "id": "event-1"}},
                {},
            ],
        }
    )

    resources = FhirClient.flatten_bundle(bundle)

    assert len(resources) == 1
    assert resources[0].resource_type == "Questionnaire"


def test_search_resource_returns_a_bundle():
    client = FhirClient()
    response = Mock()
    response.json.return_value = {
        "resourceType": "Bundle",
        "type": "searchset",
        "entry": [],
    }
    client.session.get = Mock(return_value=response)

    result = client.search_resource("Questionnaire")

    assert isinstance(result, Bundle)
    client.session.get.assert_called_once_with(
        "https://fhir.example.test/Questionnaire",
        params=None,
    )


def test_get_practitioner_by_email_uses_telecom_query():
    client = FhirClient()
    response = Mock()
    response.json.return_value = {
        "resourceType": "Bundle",
        "type": "searchset",
        "entry": [
            {
                "resource": {
                    "resourceType": "Practitioner",
                    "id": "practitioner-1",
                    "telecom": [{"system": "email", "value": "user@example.test"}],
                }
            }
        ],
    }
    client.session.get = Mock(return_value=response)

    result = client.get_practitioner_by_email("user@example.test")

    assert result.id == "practitioner-1"
    client.session.get.assert_called_once_with(
        "https://fhir.example.test/Practitioner",
        params={"telecom": "user@example.test"},
    )


def test_get_practitioner_by_email_rejects_ambiguous_results():
    client = FhirClient()
    response = Mock()
    response.json.return_value = {
        "resourceType": "Bundle",
        "type": "searchset",
        "entry": [
            {"resource": {"resourceType": "Practitioner", "id": "one"}},
            {"resource": {"resourceType": "Practitioner", "id": "two"}},
        ],
    }
    client.session.get = Mock(return_value=response)

    from api.services.fhir_client import AmbiguousPractitionerError

    try:
        client.get_practitioner_by_email("user@example.test")
    except AmbiguousPractitionerError:
        pass
    else:
        raise AssertionError("Expected ambiguous Practitioner lookup to fail")


def test_create_resource_sends_json_payload():
    client = FhirClient()
    response = Mock()
    response.json.return_value = {"resourceType": "Questionnaire"}
    client.session.post = Mock(return_value=response)
    resource = FhirResource(resourceType="Questionnaire", id="event-1")

    client.create_resource("Questionnaire", resource)

    client.session.post.assert_called_once_with(
        "https://fhir.example.test/Questionnaire",
        json=resource,
    )

from api.models.bundle import Bundle
from api.models.fhir_resource import FhirResource


def test_fhir_resource_accepts_fhir_alias_and_extra_fields():
    resource = FhirResource.model_validate(
        {
            "resourceType": "Questionnaire",
            "id": "questionnaire-1",
            "title": "Example event",
        }
    )

    assert resource.resource_type == "Questionnaire"
    assert resource.id == "questionnaire-1"
    assert resource.title == "Example event"


def test_fhir_resource_serializes_with_fhir_alias():
    resource = FhirResource(resourceType="Questionnaire", id="questionnaire-1")

    assert resource.model_dump(by_alias=True)["resourceType"] == "Questionnaire"


def test_bundle_parses_entries_and_nested_resources():
    bundle = Bundle.model_validate(
        {
            "resourceType": "Bundle",
            "type": "searchset",
            "entry": [
                {
                    "resource": {
                        "resourceType": "Practitioner",
                        "id": "practitioner-1",
                    }
                },
                {"fullUrl": "https://fhir.example.test/Practitioner/2"},
            ],
        }
    )

    assert bundle.resource_type == "Bundle"
    assert bundle.type == "searchset"
    assert bundle.entry[0].resource.id == "practitioner-1"
    assert bundle.entry[1].resource is None


def test_bundle_defaults_entry_to_empty_list():
    bundle = Bundle(resourceType="Bundle", type="searchset")

    assert bundle.entry == []

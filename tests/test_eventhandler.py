from api.models.fhir_resource import FhirResource
from api.services.eventhandler import find_user, filter_by_event, parse_event_data


def resource(resource_type: str, **fields) -> FhirResource:
    return FhirResource(resourceType=resource_type, **fields)


def test_filter_by_event_matches_questionnaire_reference():
    registration = {"questionnaire": "Questionnaire/event-1"}

    assert filter_by_event(registration, "event-1") is True
    assert filter_by_event(registration, "event-2") is False


def test_find_user_matches_subject_id():
    assert find_user({"id": "user-1"}, "user-1") is True
    assert find_user({"id": "user-1"}, "user-2") is False


def test_parse_event_data_builds_columns_rows_and_attachments():
    events = [
        resource(
            "Questionnaire",
            id="event-1",
            title="Example event",
            item=[
                {"linkId": "1", "text": "Onboarding"},
                {"linkId": "2", "text": "Search EDRS"},
            ],
        )
    ]
    registrations = [
        {
            "id": "registration-1",
            "questionnaire": "Questionnaire/event-1",
            "subject": {"reference": "Practitioner/user-1"},
            "item": [
                {
                    "linkId": "1",
                    "answer": [{"valueCoding": {"code": "complete"}}],
                    "extension": [{"valueAttachment": {"url": "minio://attachment-1"}}],
                }
            ],
        }
    ]
    users = [
        {
            "id": "user-1",
            "name": [{"text": "Jane Doe"}],
            "telecom": [{"value": "jane@example.test"}],
        }
    ]

    result = parse_event_data(events, registrations, users)

    assert result == {
        "events": [
            {
                "id": "event-1",
                "title": "Example event",
                "cols": {"1": "Onboarding", "2": "Search EDRS"},
                "rows": [
                    {
                        "name": "Jane Doe",
                        "email": "jane@example.test",
                        "registrationId": "registration-1",
                        "attachments": {"1": "minio://attachment-1"},
                        "1": "complete",
                    }
                ],
            }
        ]
    }


def test_parse_event_data_does_not_mix_registrations_between_events():
    events = [
        resource("Questionnaire", id="event-1", title="One", item=[]),
        resource("Questionnaire", id="event-2", title="Two", item=[]),
    ]
    registrations = [
        {
            "id": "registration-1",
            "questionnaire": "Questionnaire/event-1",
            "subject": {"reference": "Practitioner/user-1"},
            "item": [],
        }
    ]
    users = [{"id": "user-1", "name": [{"text": "Jane Doe"}], "telecom": [{"value": "jane@example.test"}]}]

    result = parse_event_data(events, registrations, users)

    assert len(result["events"][0]["rows"]) == 1
    assert result["events"][1]["rows"] == []

from api.models.practitioner import ContactPoint, HumanName, Practitioner
from api.models.questionnaire import Questionnaire, QuestionnaireItem
from api.models.fhir_types import CodeableConcept, Coding, Identifier
from api.models.questionnaire_response import (
    QuestionnaireResponse,
    QuestionnaireResponseAnswer,
    QuestionnaireResponseItem,
    Reference,
)
from api.services.eventhandler import (
    filter_by_event,
    find_user,
    parse_event_data,
)


def make_questionnaire(
    resource_id: str,
    title: str,
    items: list[QuestionnaireItem],
) -> Questionnaire:
    return Questionnaire(
        resourceType="Questionnaire",
        id=resource_id,
        title=title,
        item=items,
    )


def make_registration(
    resource_id: str,
    event_id: str,
    items: list[QuestionnaireResponseItem],
) -> QuestionnaireResponse:
    return QuestionnaireResponse(
        resourceType="QuestionnaireResponse",
        id=resource_id,
        questionnaire=f"Questionnaire/{event_id}",
        subject=Reference(reference="Practitioner/user-1"),
        item=items,
    )


def make_practitioner(resource_id: str = "user-1") -> Practitioner:
    return Practitioner(
        resourceType="Practitioner",
        id=resource_id,
        identifier=[
            Identifier(
                type=CodeableConcept(
                    coding=[
                        Coding(
                            system="https://heat.icl.gtri.org/hapi-fhir-public/fhir/CodeSystem/624454",
                            code="raven-user",
                        )
                    ]
                ),
                value=resource_id,
            )
        ],
        name=[HumanName(text="Jane Doe")],
        telecom=[ContactPoint(value="jane@example.test")],
    )


def test_filter_by_event_matches_questionnaire_reference():
    registration = make_registration("registration-1", "event-1", [])

    assert filter_by_event(registration, "event-1") is True
    assert filter_by_event(registration, "event-2") is False


def test_find_user_matches_subject_id():
    user = make_practitioner()

    assert find_user(user, "user-1") is True
    assert find_user(user, "user-2") is False


def test_parse_event_data_builds_columns_rows_and_attachments():
    events = [
        make_questionnaire(
            "event-1",
            "Example event",
            [
                QuestionnaireItem(linkId="1", text="Onboarding"),
                QuestionnaireItem(linkId="2", text="Search EDRS"),
            ],
        )
    ]
    registrations = [
        make_registration(
            "registration-1",
            "event-1",
            [
                QuestionnaireResponseItem(
                    linkId="1",
                    answer=[
                        QuestionnaireResponseAnswer(
                            valueCoding={"code": "complete"}
                        )
                    ],
                )
            ],
        )
    ]
    users = [make_practitioner()]

    result = parse_event_data(events, registrations, users)

    assert result.events[0].id == "event-1"
    assert result.events[0].title == "Example event"
    assert result.events[0].cols == {
        "1": "Onboarding",
        "2": "Search EDRS",
    }
    assert len(result.events[0].rows) == 1
    assert result.events[0].rows[0].name == "Jane Doe"
    assert result.events[0].rows[0].email == "jane@example.test"
    assert result.events[0].rows[0].user_id == "user-1"
    assert result.events[0].rows[0].registration_id == "registration-1"
    assert result.events[0].rows[0].statuses[0].column_id == "1"
    assert result.events[0].rows[0].statuses[0].value == "complete"


def test_parse_event_data_does_not_mix_registrations_between_events():
    events = [
        make_questionnaire("event-1", "One", []),
        make_questionnaire("event-2", "Two", []),
    ]
    registrations = [make_registration("registration-1", "event-1", [])]
    users = [make_practitioner()]

    result = parse_event_data(events, registrations, users)

    assert len(result.events[0].rows) == 1
    assert result.events[1].rows == []

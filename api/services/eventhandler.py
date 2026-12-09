from api.models.event import Event, EventResponse, EventRow, EventTestStatus
from api.models.practitioner import Practitioner
from api.models.questionnaire import Questionnaire
from api.models.questionnaire_response import (
    QuestionnaireResponse,
    QuestionnaireResponseItem,
)
from api.models.user import User
from api.services.fhir_client import FhirClient

'''
Event Handler
- Combines Questionnaire, QuestionnaireResponse, and Practitioner resources into an object suitable for Angular Material Tables.
'''

def get_event_data(fhirclient: FhirClient) -> EventResponse:
    users = fhirclient.search_resource("Practitioner?_count=100&identifier:of-type=%7Craven-user%7C")# requests.get(f'{mdi_fhir_server}/Practitioner?identifier:of-type=%7Craven-user%7C', auth=auth)
    users_flat = fhirclient.flatten_bundle(users)
    events = fhirclient.search_resource("Questionnaire?_count=100")
    events_flat = fhirclient.flatten_bundle(events)
    registrations = fhirclient.search_resource("QuestionnaireResponse?_count=100")
    registrations_flat = fhirclient.flatten_bundle(registrations)

    users_typed = fhirclient.base_resource_to_type(users_flat, Practitioner)
    events_typed = fhirclient.base_resource_to_type(events_flat, Questionnaire)
    registrations_typed = fhirclient.base_resource_to_type(registrations_flat, QuestionnaireResponse)

    parsed = parse_event_data(events_typed, registrations_typed, users_typed)
    return parsed

def parse_event_data(
        events: list[Questionnaire],
        registrations: list[QuestionnaireResponse],
        users: list[Practitioner],
        ) -> EventResponse:
    event_data = EventResponse(events=[])
    for event_questionnaire in events:
        event = questionnaire_to_event(event_questionnaire)
        
        this_events_registrations = [
            registration
            for registration in registrations
            if filter_by_event(registration, event.id)
        ]

        for reg in this_events_registrations:
            subject = reg.subject
            if subject is None or subject.reference is None:
                continue
            subject_id = subject.reference.split("/")[-1]
            user_resource = next(
                (user for user in users if find_user(user, subject_id)),
                None,
            )
            
            if user_resource is None:
                continue
            
            user = practitioner_to_user(user_resource)

            # Skip if no related user found.
            if user is None:
                continue

            user_id = FhirClient.get_raven_user_id(user_resource)
            if user_id is None:
                continue

            # Skip if no ID for association.
            # Note: FHIR Resources from the server should always have an ID.
            if reg.id is None:
                continue

            statuses: list[EventTestStatus] = []

            for reg_item in reg.item:
                test_status = EventTestStatus(
                    column_id=reg_item.link_id,
                    value=get_response_code(reg_item) or "Unknown",
                    attachment=get_attachment_url(reg_item)
                )
                statuses.append(test_status)

            row_data = EventRow(
                name=user.name,
                email=user.email,
                user_id=user_id,
                registration_id=reg.id,
                statuses=statuses
            )

            event.rows.append(row_data)
        event_data.events.append(event)
    return event_data

# Convert FHIR Questionnaire to Event object
def questionnaire_to_event(questionnaire: Questionnaire) -> Event:
    if questionnaire.id is None:
        raise ValueError(
            "Cannot create an Event from a Questionnaire without an id"
        )

    columns = {
       item.link_id: item.text
        for item in questionnaire.item
        if item.text is not None
    }

    return Event(
        id=questionnaire.id,
        title=questionnaire.title,
        cols=columns,
        rows= [])

def practitioner_to_user(practitioner: Practitioner) -> User | None:
    if practitioner.id is None:
        return None

    name = next(
        (entry.text for entry in practitioner.name if entry.text),
        "Unknown",
    )
    email = next(
        (entry.value for entry in practitioner.telecom if entry.value),
        "Unknown",
    )

    return User(
        id=practitioner.id,
        name=name,
        email=email,
    )


def get_response_code(item: QuestionnaireResponseItem) -> str | None:
    answer = next(iter(item.answer), None)

    if answer is None or answer.value_coding is None:
        return None

    return answer.value_coding.code


def get_attachment_url(item: QuestionnaireResponseItem) -> str | None:
    attachment = next(
        (
            extension.value_attachment
            for extension in item.extension
            if extension.value_attachment is not None
        ),
        None,
    )

    return attachment.url if attachment is not None else None

# Check if QR's reference is to the specific event (Questionnaire)
def filter_by_event(registration: QuestionnaireResponse, event_id: str):
    questionnaire_reference_id = registration.questionnaire.split("/")[-1]
    return questionnaire_reference_id == event_id

# Filter Users by Registration Subject
def find_user(user: Practitioner, subject_id: str):
    user_id = user.id
    value = user_id == subject_id
    return value

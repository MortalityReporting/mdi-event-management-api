from dataclasses import dataclass


@dataclass(frozen=True)
class ErrorDefinition:
    error: str
    message: str

MISSING_PERMISSIONS = ErrorDefinition(
    error="Missing Permissions",
    message=(
        "Missing proper user permissions to access the requested route. "
        "If this is a mistake, please contact the Raven Administrators."
    )
)
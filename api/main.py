import json
import typing
from typing import Annotated, Any

from fastapi import (
    Depends,
    FastAPI,
    Form,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
    OAuth2PasswordBearer,
)
from minio import S3Error
from starlette.responses import JSONResponse

from api.constants import MISSING_PERMISSIONS
from api.models.event import EventResponse
from api.services.eventhandler import get_event_data
from api.services.fhir_client import (
    AmbiguousPractitionerError,
    FhirClient,
    PractitionerNotFoundError,
    get_fhir_client,
)
from api.services.minio_client import MinioClient, get_minio_client
from api.utils.settings import get_settings
from api.utils.token import VerifyToken, get_email, user_has_scope

__title__ = "Raven Event Management API"
__version__ = "0.3.0"


class PrettyJSONResponse(Response):
    media_type = "application/json"
    def render(self, content: typing.Any) -> bytes:
        return json.dumps(
            content,
            ensure_ascii=False,
            allow_nan=False,
            indent=4,
            separators=(", ", ": "),
        ).encode("utf-8")

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="token",
    scopes={"admin": "Able to access admin panel."},
)

token_auth_scheme = HTTPBearer()
settings = get_settings()

TokenCredentials = Annotated[
    HTTPAuthorizationCredentials,
    Depends(token_auth_scheme),
]
FhirClientDependency = Annotated[
    FhirClient,
    Depends(get_fhir_client),
]
MinioClientDependency = Annotated[
    MinioClient,
    Depends(get_minio_client),
]

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

"""
Provides basic information about the application.
"""
@app.get("/info", response_class=PrettyJSONResponse)
async def info():
    return {"Application": __title__, "Version": __version__}

"""
Provides access to the Admin Panel for verified users.
"""
@app.get(
    "/admin-panel",
    response_class=PrettyJSONResponse,
    response_model=EventResponse,
)
async def getAdminPanel(
    response: JSONResponse,
    token: TokenCredentials,
    fhir_client: FhirClientDependency,
):
    """A valid access token is required to access this route"""
    result = VerifyToken(token.credentials).verify()

    if result.get("status"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=result,
            headers={"WWW-Authenticate": "Bearer"},
        )

    scope_result = user_has_scope("admin", result)
    if not scope_result:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": MISSING_PERMISSIONS.error,
                "message": MISSING_PERMISSIONS.message
            },
        )

    return get_event_data(fhir_client)


"""
Allows users to upload a file from a test to Minio.
"""
@app.post("/attachment/upload", response_class=PrettyJSONResponse)
async def postFile(
    file: UploadFile,
    event_id: Annotated[str, Form()],
    test_id: Annotated[str, Form()],
    response: JSONResponse,
    token: TokenCredentials,
    minio_client: MinioClientDependency,
    fhir_client: FhirClientDependency,
):
    """A valid access token is required to access this route"""
    result = VerifyToken(token.credentials).verify()
    if result.get("status"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=result,
            headers={"WWW-Authenticate": "Bearer"},
        )
    email = get_email(result)
    if email is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token does not contain an email claim",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        practitioner = fhir_client.get_practitioner_by_email(email)
    except PractitionerNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Authenticated user was not found in FHIR",
        ) from error
    except AmbiguousPractitionerError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Authenticated user matches multiple FHIR Practitioners",
        ) from error

    user_id = fhir_client.get_raven_user_id(practitioner)
    print(user_id)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="FHIR Practitioner has no Raven user identifier",
        )
    
    try: 
        result = minio_client.upload_file(
            file,
            user_id,
            event_id,
            test_id)
    except S3Error as e:
        raise HTTPException(
            status_code=500,
            detail="Attachment upload failed",
        ) from e
    else:
        return {
            "bucket": result.bucket_name,
            "filename": result.object_name
        }

@app.post("/attachment/download")
async def getFile(
    event_id: Annotated[str, Form()],
    test_id: Annotated[str, Form()],
    response: StreamingResponse,
    token: TokenCredentials,
    minio_client: MinioClientDependency,
    fhir_client: FhirClientDependency,
):
    """A valid access token is required to access this route"""
    result = VerifyToken(token.credentials).verify()
    if result.get("status"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=result,
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    scope_result = user_has_scope("admin", result)
    if not scope_result:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": MISSING_PERMISSIONS.error,
                "message": MISSING_PERMISSIONS.message
            },
        )
    
    user_id = find_user_id(result, fhir_client)
    stream = minio_client.stream_object(user_id, event_id, test_id)
    headers =  {
        "Content-Disposition": f"attachment; filename=\"{test_id}.zip\""
    }
    return StreamingResponse(stream, headers=headers)

def find_user_id(result: dict[str, Any], fhir_client: FhirClient) -> str:
    email = get_email(result)
    if email is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token does not contain an email claim",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        practitioner = fhir_client.get_practitioner_by_email(email)
    except PractitionerNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Authenticated user was not found in FHIR",
        ) from error
    except AmbiguousPractitionerError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Authenticated user matches multiple FHIR Practitioners",
        ) from error

    user_id = fhir_client.get_raven_user_id(practitioner)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="FHIR Practitioner has no Raven user identifier",
        )

    return user_id

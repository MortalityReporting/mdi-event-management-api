import json
import typing
from typing import Annotated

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
from fastapi.security import HTTPBearer, OAuth2PasswordBearer
from sqlalchemy import text
from sqlalchemy.orm import Session
from starlette.responses import JSONResponse

from api.constants import ERRORS
from api.models.event import EventResponse
from api.services.eventhandler import get_event_data
from api.services.fhirclient import FhirClient, get_fhir_client
from api.services.miniohandler import MinioClient
from api.utils.database import create_connection
from api.utils.settings import get_settings
from api.utils.token import VerifyToken, userHasScope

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
minio_client = MinioClient()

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
    token: str = Depends(token_auth_scheme),
    fhir_client: FhirClient = Depends(get_fhir_client),
):
    """A valid access token is required to access this route"""
    result = VerifyToken(token.credentials).verify()
    scope_result = userHasScope("admin", result)

    if result.get("status"):
        response.status_code = status.HTTP_400_BAD_REQUEST
        return result
    
    if not scope_result:
        response.status_code = status.HTTP_403_FORBIDDEN
        return {
            "code": response.status_code,
            "error": ERRORS['SECURITY_ERRORS']['MISSING_PERMISSIONS']['NAME'],
            "message": ERRORS['SECURITY_ERRORS']['MISSING_PERMISSIONS']['DESC'],
        }

    return get_event_data(fhir_client)


"""
Allows users to upload a file from a test to Minio.
"""
@app.post("/attachment/upload", response_class=PrettyJSONResponse)
async def postFile(file: UploadFile, event: Annotated[str, Form()], response: JSONResponse, token: str = Depends(token_auth_scheme)):
    """A valid access token is required to access this route"""
    result = VerifyToken(token.credentials).verify()
    if result.get("status"):
        response.status_code = status.HTTP_400_BAD_REQUEST
        return result
    
    try: 
        result = minio_client.upload_file(file=file, bucket_name=event)
    except HTTPException as e:
        raise e
    else:
        return {
            "bucket": result.bucket_name,
            "filename": result.object_name
        }

@app.post("/attachment/download")
async def getFile(bucket: Annotated[str, Form()], filename: Annotated[str, Form()], response: StreamingResponse, token: str= Depends(token_auth_scheme)):
    """A valid access token is required to access this route"""
    result = VerifyToken(token.credentials).verify()
    if result.get("status"):
        response.status_code = status.HTTP_400_BAD_REQUEST
        return result
    
    scope_result = userHasScope("admin", result)
    if not scope_result:
        response.status_code = status.HTTP_403_FORBIDDEN
        return {
            "code": response.status_code,
            "error": ERRORS['SECURITY_ERRORS']['MISSING_PERMISSIONS']['NAME'],
            "message": ERRORS['SECURITY_ERRORS']['MISSING_PERMISSIONS']['DESC'],
        }
    
    response = minio_client.stream_object(bucket, filename)
    headers =  {
        "Content-Disposition": f"attachment; filename=\"{filename}\""
    }
    return StreamingResponse(response, headers=headers)

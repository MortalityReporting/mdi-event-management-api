from collections.abc import Mapping
from typing import Any

import jwt
from pydantic import BaseModel

from api.utils.settings import get_settings


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: str | None = None
    scopes: list[str] = []

class VerifyToken():
    def __init__(self, token: str):
            self.token = token
            self.settings = get_settings()

            # This gets the JWKS from a given URL and does processing so you can
            # use any of the keys available
            jwks_url = f'https://{self.settings.domain}/.well-known/jwks.json'
            self.jwks_client = jwt.PyJWKClient(jwks_url)

    def verify(self):
        # This gets the 'kid' from the passed token
        try:
            self.signing_key = self.jwks_client.get_signing_key_from_jwt(
                self.token
            ).key
        except jwt.exceptions.PyJWKClientError as error:
            return {"status": "error", "msg": error.__str__()}
        except jwt.exceptions.DecodeError as error:
            return {"status": "error", "msg": error.__str__()}

        try:
            payload = jwt.decode(
                self.token,
                self.signing_key,
                algorithms=self.settings.algorithms,
                audience=self.settings.api_audience,
                issuer=self.settings.issuer,
            )
        except jwt.InvalidTokenError as e:
            return {"status": "error", "message": str(e)}

        return payload
    
def user_has_scope(scope: str, token_result: Mapping[str, Any]) -> bool:
    scopes = token_result.get("scope")

    if not isinstance(scopes, str):
        return False
    
    return scope in scopes.split(" ")

def get_email(token_result: Mapping[str, Any]) -> str | None:
    email = token_result.get("email")

    if not isinstance(email, str) or not email:
        return None

    return email
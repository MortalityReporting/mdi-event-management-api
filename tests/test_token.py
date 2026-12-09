from unittest.mock import Mock, patch

import jwt

from api.utils.token import VerifyToken, user_has_scope


def test_user_has_scope_accepts_matching_scope():
    assert user_has_scope("admin", {"scope": "openid admin"}) is True


def test_user_has_scope_rejects_missing_or_different_scope():
    assert user_has_scope("admin", {}) is False
    assert user_has_scope("admin", {"scope": "openid user"}) is False


def test_verify_token_returns_payload_for_valid_token():
    verifier = VerifyToken("token")
    verifier.jwks_client = Mock()
    verifier.jwks_client.get_signing_key_from_jwt.return_value.key = "secret"

    with patch("api.utils.token.jwt.decode", return_value={"sub": "user-1", "scope": "admin"}) as decode:
        result = verifier.verify()

    assert result == {"sub": "user-1", "scope": "admin"}
    decode.assert_called_once_with(
        "token", "secret", algorithms=["RS256"], audience="mdi-api", issuer="https://auth.example.test/"
    )


def test_verify_token_returns_error_when_key_lookup_fails():
    verifier = VerifyToken("token")
    verifier.jwks_client = Mock()
    verifier.jwks_client.get_signing_key_from_jwt.side_effect = jwt.exceptions.PyJWKClientError("key lookup failed")

    result = verifier.verify()

    assert result["status"] == "error"
    assert "key lookup failed" in result["msg"]


def test_verify_token_returns_error_when_decode_fails():
    verifier = VerifyToken("token")
    verifier.jwks_client = Mock()
    verifier.jwks_client.get_signing_key_from_jwt.return_value.key = "secret"

    with patch("api.utils.token.jwt.decode", side_effect=jwt.exceptions.InvalidAudienceError("invalid audience")):
        result = verifier.verify()

    assert result["status"] == "error"
    assert "invalid audience" in result["message"]

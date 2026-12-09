import pytest

from api.services.fhir_client import get_fhir_client
from api.utils.settings import get_settings


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch):
    values = {
        "DB_CONN_STRING": "postgresql://test:test@localhost/test",
        "RAVEN_FHIR_SERVER": "https://fhir.example.test",
        "RAVEN_FHIR_SERVER_BASIC_AUTH": "client:secret",
        "DOMAIN": "auth.example.test",
        "API_AUDIENCE": "mdi-api",
        "ISSUER": "https://auth.example.test/",
        "ALGORITHMS": '["RS256"]',
        "MINIO_ENDPOINT": "minio.example.test:9000",
        "MINIO_USER": "minio-user",
        "MINIO_SECRET": "minio-secret",
        "MINIO_BUCKET": "attachments",
    }

    for name, value in values.items():
        monkeypatch.setenv(name, value)

    get_settings.cache_clear()
    get_fhir_client.cache_clear()
    yield
    get_settings.cache_clear()
    get_fhir_client.cache_clear()

import pytest
from pydantic import ValidationError

from api.utils.settings import Settings, get_settings


def test_settings_load_required_environment_values():
    settings = get_settings()

    assert settings.db_conn_string.startswith("postgresql://")
    assert settings.raven_fhir_server == "https://fhir.example.test"
    assert settings.minio_endpoint == "minio.example.test:9000"


def test_environment_values_override_dotenv(monkeypatch, tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("RAVEN_FHIR_SERVER=https://dotenv.example.test\n")
    monkeypatch.setenv("RAVEN_FHIR_SERVER", "https://environment.example.test")

    settings = Settings(_env_file=env_file)

    assert settings.raven_fhir_server == "https://environment.example.test"


def test_extra_environment_values_are_ignored(monkeypatch):
    monkeypatch.setenv("UNUSED_SETTING", "ignored")

    settings = get_settings()

    assert not hasattr(settings, "unused_setting")


def test_missing_required_setting_raises_validation_error(monkeypatch):
    monkeypatch.delenv("DB_CONN_STRING")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_get_settings_is_cached():
    assert get_settings() is get_settings()


def test_clearing_settings_cache_creates_new_instance():
    first = get_settings()
    get_settings.cache_clear()

    assert first is not get_settings()

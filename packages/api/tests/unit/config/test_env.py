from pathlib import Path

import pytest
from pydantic import SecretStr, ValidationError

from equicast_api import _config as config
from equicast_api._config import AuthMode, Settings, get_settings


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Start from no EQUICAST_API_* variables, whatever the test run set."""
    import os

    for name in list(os.environ):
        if name.startswith("EQUICAST_API_"):
            monkeypatch.delenv(name)
    get_settings.cache_clear()


def fresh(**values: object) -> Settings:
    return Settings(_env_file=None, **values)  # type: ignore[arg-type, call-arg]


# --- AuthMode -----------------------------------------------------------------------------------


def test_the_auth_modes() -> None:
    assert [mode.value for mode in AuthMode] == ["none", "api_key"]
    assert AuthMode.NONE == "none"  # type: ignore[comparison-overlap]
    assert AuthMode("api_key") is AuthMode.API_KEY


def test_an_unknown_auth_mode_is_refused() -> None:
    with pytest.raises(ValueError, match="is not a valid AuthMode"):
        AuthMode("basic")


# --- defaults -----------------------------------------------------------------------------------


def test_the_defaults() -> None:
    settings = fresh()
    assert settings.host == "127.0.0.1"
    assert settings.port == 8000
    assert settings.docs_enabled is False
    assert settings.max_body_bytes == 1_048_576
    assert settings.cors_origins == []
    assert settings.auth_mode is AuthMode.API_KEY
    assert settings.api_keys == []


def test_the_default_mode_requires_a_key() -> None:
    with pytest.raises(ValueError, match="EQUICAST_API_API_KEYS"):
        fresh().check_auth()


# --- reading the environment --------------------------------------------------------------------


def test_values_come_from_prefixed_environment_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EQUICAST_API_HOST", "0.0.0.0")  # noqa: S104
    monkeypatch.setenv("EQUICAST_API_PORT", "9001")
    monkeypatch.setenv("EQUICAST_API_DOCS_ENABLED", "true")
    monkeypatch.setenv("EQUICAST_API_MAX_BODY_BYTES", "10")
    monkeypatch.setenv("EQUICAST_API_AUTH_MODE", "none")
    settings = fresh()
    assert (settings.host, settings.port) == ("0.0.0.0", 9001)  # noqa: S104
    assert settings.docs_enabled is True
    assert settings.max_body_bytes == 10
    assert settings.auth_mode is AuthMode.NONE


def test_lists_are_given_as_json(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EQUICAST_API_CORS_ORIGINS", '["https://a.example", "https://b.example"]')
    monkeypatch.setenv("EQUICAST_API_API_KEYS", '["one", "two"]')
    settings = fresh()
    assert settings.cors_origins == ["https://a.example", "https://b.example"]
    assert [key.get_secret_value() for key in settings.api_keys] == ["one", "two"]


def test_names_are_not_case_sensitive(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("equicast_api_port", "9002")
    assert fresh().port == 9002


def test_other_variables_and_unknown_names_are_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PORT", "1234")
    monkeypatch.setenv("EQUICAST_API_NOT_A_SETTING", "x")
    assert fresh().port == 8000


def test_keyword_arguments_win_over_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EQUICAST_API_PORT", "9001")
    assert fresh(port=7000).port == 7000


def test_an_env_file_is_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = tmp_path
    (folder / ".env").write_text(
        "EQUICAST_API_PORT=9100\nEQUICAST_API_HOST=10.0.0.1\n", encoding="utf-8"
    )
    monkeypatch.chdir(folder)
    settings = Settings()
    assert (settings.port, settings.host) == (9100, "10.0.0.1")


def test_the_environment_wins_over_the_env_file(
    tmp_path: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / ".env").write_text("EQUICAST_API_PORT=9100\n", encoding="utf-8")  # type: ignore[operator]
    monkeypatch.chdir(tmp_path)  # type: ignore[arg-type]
    monkeypatch.setenv("EQUICAST_API_PORT", "9200")
    assert Settings().port == 9200


@pytest.mark.parametrize("value", ["0", "-1"])
def test_the_body_limit_must_be_positive(value: str) -> None:
    with pytest.raises(ValidationError):
        fresh(max_body_bytes=int(value))


def test_a_port_must_be_a_number(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EQUICAST_API_PORT", "http")
    with pytest.raises(ValidationError):
        fresh()


def test_an_unknown_auth_mode_in_the_environment_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("EQUICAST_API_AUTH_MODE", "basic")
    with pytest.raises(ValidationError):
        fresh()


# --- secrets ------------------------------------------------------------------------------------


def test_keys_are_secret_strings_that_do_not_show_in_the_repr() -> None:
    settings = fresh(api_keys=["s3cret"])
    assert all(isinstance(key, SecretStr) for key in settings.api_keys)
    assert "s3cret" not in repr(settings)
    assert "s3cret" not in str(settings)


# --- check_auth ---------------------------------------------------------------------------------


def test_a_key_satisfies_the_check_and_the_settings_come_back() -> None:
    settings = fresh(api_keys=["s3cret"])
    assert settings.check_auth() is settings


def test_no_authentication_needs_no_key() -> None:
    settings = fresh(auth_mode="none")
    assert settings.check_auth() is settings


def test_the_error_names_the_way_out() -> None:
    with pytest.raises(ValueError, match="EQUICAST_API_AUTH_MODE=none"):
        fresh().check_auth()


# --- get_settings -------------------------------------------------------------------------------


def test_the_settings_are_read_once(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EQUICAST_API_PORT", "9001")
    first = get_settings()
    monkeypatch.setenv("EQUICAST_API_PORT", "9002")
    assert get_settings() is first
    assert first.port == 9001


def test_clearing_the_cache_reads_them_again(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EQUICAST_API_PORT", "9001")
    get_settings()
    monkeypatch.setenv("EQUICAST_API_PORT", "9002")
    get_settings.cache_clear()
    assert get_settings().port == 9002


def test_the_module_prefix() -> None:
    assert config.Settings.model_config["env_prefix"] == "EQUICAST_API_"

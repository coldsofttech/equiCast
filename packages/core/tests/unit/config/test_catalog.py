from __future__ import annotations

import tomllib
from collections.abc import Iterator
from pathlib import Path

import pytest

from equicast._config import _catalog as catalog


@pytest.fixture(autouse=True)
def _fresh_caches() -> Iterator[None]:
    catalog._read_toml.cache_clear()
    catalog._read_json.cache_clear()
    yield
    catalog._read_toml.cache_clear()
    catalog._read_json.cache_clear()


# --- locations ----------------------------------------------------------------------------------


def test_the_folders_sit_beside_the_catalog() -> None:
    assert Path(catalog.__file__).parent == catalog._CONFIG_DIR
    assert catalog._CONFIG_DIR.parent / "data" == catalog._DATA_DIR
    assert catalog._CONFIG_DIR.parent / "templates" == catalog._TEMPLATES_DIR


def test_the_file_names() -> None:
    assert catalog._USERS == "users.core.toml"
    assert catalog._ACCOUNTS == "accounts.core.toml"
    assert catalog._PIES == "pies.core.toml"
    assert catalog._HOLDINGS == "holdings.core.toml"
    assert catalog._PREFERENCES == "preferences.core.toml"
    assert catalog._MARKET == "market.core.toml"
    assert catalog._ISIN == "isin.core.toml"
    assert catalog._TICKERS == "tickers.core.toml"
    assert catalog._FUND_FAMILIES == "fund-families.core.toml"
    assert catalog._INDEX_PROVIDERS == "index-providers.core.toml"
    assert catalog._LOGGING == "logging.core.toml"
    assert catalog._PATHS == "paths.core.toml"


@pytest.mark.parametrize(
    "name",
    [
        catalog._USERS,
        catalog._ACCOUNTS,
        catalog._PIES,
        catalog._HOLDINGS,
        catalog._PREFERENCES,
        catalog._MARKET,
        catalog._ISIN,
        catalog._TICKERS,
        catalog._FUND_FAMILIES,
        catalog._INDEX_PROVIDERS,
        catalog._LOGGING,
        catalog._PATHS,
    ],
)
def test_every_shipped_toml_file_exists_and_parses(name: str) -> None:
    path = catalog._CONFIG_DIR / name
    assert path.is_file()
    assert isinstance(tomllib.loads(path.read_text(encoding="utf-8")), dict)


@pytest.mark.parametrize("name", ["isin.md.tmpl", "ticker.md.tmpl"])
def test_the_shipped_templates_exist(name: str) -> None:
    assert (catalog._TEMPLATES_DIR / name).is_file()


# --- read_toml ----------------------------------------------------------------------------------


@pytest.fixture
def config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(catalog, "_CONFIG_DIR", tmp_path)
    return tmp_path


def test_read_toml_parses_a_file(config: Path) -> None:
    (config / "x.toml").write_text('[section]\nkey = "value"\nnumber = 3\n', encoding="utf-8")
    assert catalog._read_toml("x.toml") == {"section": {"key": "value", "number": 3}}


def test_read_toml_reads_a_file_in_a_subfolder(config: Path) -> None:
    (config / "sub").mkdir()
    (config / "sub" / "y.toml").write_text("a = 1\n", encoding="utf-8")
    assert catalog._read_toml("sub/y.toml") == {"a": 1}


def test_read_toml_reads_text_as_utf_8(config: Path) -> None:
    (config / "u.toml").write_text('name = "£ € ₹"\n', encoding="utf-8")
    assert catalog._read_toml("u.toml") == {"name": "£ € ₹"}


def test_read_toml_reads_a_file_once(config: Path) -> None:
    path = config / "x.toml"
    path.write_text("a = 1\n", encoding="utf-8")
    first = catalog._read_toml("x.toml")
    path.write_text("a = 2\n", encoding="utf-8")
    assert catalog._read_toml("x.toml") is first
    assert catalog._read_toml("x.toml") == {"a": 1}


def test_read_toml_reads_again_after_the_cache_is_cleared(config: Path) -> None:
    path = config / "x.toml"
    path.write_text("a = 1\n", encoding="utf-8")
    catalog._read_toml("x.toml")
    path.write_text("a = 2\n", encoding="utf-8")
    catalog._read_toml.cache_clear()
    assert catalog._read_toml("x.toml") == {"a": 2}


def test_read_toml_of_a_missing_file_raises(config: Path) -> None:
    with pytest.raises(FileNotFoundError):
        catalog._read_toml("missing.toml")


def test_read_toml_of_a_broken_file_raises(config: Path) -> None:
    (config / "bad.toml").write_text("this is = = not toml", encoding="utf-8")
    with pytest.raises(tomllib.TOMLDecodeError):
        catalog._read_toml("bad.toml")


# --- section ------------------------------------------------------------------------------------


def test_section_returns_one_table(config: Path) -> None:
    (config / "l.toml").write_text("[limits]\nname = 100\nicon = 50\n", encoding="utf-8")
    assert catalog._section("limits", "l.toml") == {"name": 100, "icon": 50}


def test_section_reads_a_shipped_file() -> None:
    assert catalog._section("live_refresh_minutes", catalog._PREFERENCES) == {"min": 1, "max": 60}


def test_section_reads_other_shipped_files() -> None:
    assert catalog._section("isin", catalog._ISIN)["issue_label"] == "isin-missing"
    assert catalog._section("market_ttl_seconds", catalog._MARKET)["news"] == 900


def test_section_of_a_missing_table_raises(config: Path) -> None:
    (config / "l.toml").write_text("[a]\nx = 1\n", encoding="utf-8")
    with pytest.raises(KeyError):
        catalog._section("b", "l.toml")


# --- data files ---------------------------------------------------------------------------------


@pytest.fixture
def data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(catalog, "_DATA_DIR", tmp_path)
    return tmp_path


def test_path_points_into_the_data_folder(data: Path) -> None:
    assert catalog._path("x.json") == data / "x.json"


def test_read_text_returns_the_text(data: Path) -> None:
    (data / "t.txt").write_text("héllo\nworld", encoding="utf-8")
    assert catalog._read_text("t.txt") == "héllo\nworld"


def test_read_text_of_a_missing_file_raises(data: Path) -> None:
    with pytest.raises(FileNotFoundError):
        catalog._read_text("missing.txt")


def test_read_json_parses_a_file(data: Path) -> None:
    (data / "d.json").write_text('{"a": [1, 2], "b": null}', encoding="utf-8")
    assert catalog._read_json("d.json") == {"a": [1, 2], "b": None}


def test_read_json_reads_a_file_once(data: Path) -> None:
    path = data / "d.json"
    path.write_text("[1]", encoding="utf-8")
    first = catalog._read_json("d.json")
    path.write_text("[2]", encoding="utf-8")
    assert catalog._read_json("d.json") is first


def test_read_json_of_a_broken_file_raises(data: Path) -> None:
    (data / "bad.json").write_text("{nope", encoding="utf-8")
    with pytest.raises(ValueError, match="Expecting"):
        catalog._read_json("bad.json")


# --- templates ----------------------------------------------------------------------------------


def test_read_template_returns_the_text(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(catalog, "_TEMPLATES_DIR", tmp_path)
    (tmp_path / "t.tmpl").write_text("Hello {name}\n", encoding="utf-8")
    assert catalog._read_template("t.tmpl") == "Hello {name}\n"


def test_read_template_is_not_cached(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(catalog, "_TEMPLATES_DIR", tmp_path)
    (tmp_path / "t.tmpl").write_text("one", encoding="utf-8")
    assert catalog._read_template("t.tmpl") == "one"
    (tmp_path / "t.tmpl").write_text("two", encoding="utf-8")
    assert catalog._read_template("t.tmpl") == "two"


def test_the_shipped_isin_template_has_its_fields() -> None:
    text = catalog._read_template("isin.md.tmpl")
    for field in (
        "ticker",
        "name",
        "exchange",
        "instrument_type",
        "provider",
        "isin",
        "unverified",
    ):
        assert "{" + field + "}" in text


def test_the_shipped_ticker_template_has_its_fields() -> None:
    text = catalog._read_template("ticker.md.tmpl")
    assert "{symbol}" in text
    assert "{instrument_type}" in text


def test_read_template_of_a_missing_file_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(catalog, "_TEMPLATES_DIR", tmp_path)
    with pytest.raises(FileNotFoundError):
        catalog._read_template("missing.tmpl")


# --- the shipped catalogue ----------------------------------------------------------------------


def test_the_limits_are_whole_positive_numbers() -> None:
    limits = (
        ("account_limits", catalog._ACCOUNTS),
        ("pie_limits", catalog._PIES),
        ("holding_limits", catalog._HOLDINGS),
        ("market_limits", catalog._MARKET),
    )
    for name, file in limits:
        values = catalog._section(name, file).values()
        assert values
        assert all(isinstance(v, int) and v > 0 for v in values)


def test_every_cache_time_is_a_positive_number_of_seconds() -> None:
    ttls = catalog._section("market_ttl_seconds", catalog._MARKET)
    assert set(ttls) == {
        "search",
        "details",
        "profile",
        "fundamentals",
        "history",
        "news",
        "events",
        "dividends",
        "ex_dividend",
        "market_open",
        "icon",
        "icon_missing",
        "missing",
    }
    assert all(isinstance(v, int) and v > 0 for v in ttls.values())


@pytest.mark.parametrize(
    ("file", "section"),
    [
        (catalog._TICKERS, "tickers"),
        (catalog._FUND_FAMILIES, "fund_families"),
        (catalog._INDEX_PROVIDERS, "index_providers"),
    ],
)
def test_every_community_list_is_configured_the_same_way(file: str, section: str) -> None:
    settings = catalog._section(section, file)
    assert settings["community_url"].startswith("https://")
    assert settings["config_dir"] == "Config"
    assert settings["cache_file"].endswith(".json")
    assert settings["max_list_bytes"] > 0
    assert settings["fetch_timeout"] > 0

import tomllib
from dataclasses import dataclass
from pathlib import Path

import pytest

from equicast.config import catalog


@pytest.fixture(autouse=True)
def _fresh_caches():
    catalog.read_toml.cache_clear()
    catalog.read_json.cache_clear()
    yield
    catalog.read_toml.cache_clear()
    catalog.read_json.cache_clear()


@dataclass(frozen=True)
class Item:
    code: str
    name: str


# --- locations ----------------------------------------------------------------------------------


def test_the_folders_sit_beside_the_catalog() -> None:
    assert Path(catalog.__file__).parent == catalog.CONFIG_DIR
    assert catalog.CONFIG_DIR.parent / "data" == catalog.DATA_DIR
    assert catalog.CONFIG_DIR.parent / "templates" == catalog.TEMPLATES_DIR


def test_the_file_names() -> None:
    assert catalog.CHOICES == "choices.toml"
    assert catalog.LIMITS == "limits.toml"
    assert catalog.ISIN == "isin.toml"
    assert catalog.FUND_FAMILIES == "families/fund.toml"
    assert catalog.INDEX_PROVIDERS == "families/index.toml"
    assert catalog.TICKERS == "tickers.toml"
    assert catalog.CACHES == "caches.toml"


@pytest.mark.parametrize(
    "name",
    [
        catalog.CHOICES,
        catalog.LIMITS,
        catalog.ISIN,
        catalog.FUND_FAMILIES,
        catalog.INDEX_PROVIDERS,
        catalog.TICKERS,
        catalog.CACHES,
    ],
)
def test_every_shipped_toml_file_exists_and_parses(name: str) -> None:
    path = catalog.CONFIG_DIR / name
    assert path.is_file()
    assert isinstance(tomllib.loads(path.read_text(encoding="utf-8")), dict)


@pytest.mark.parametrize("name", ["isin.md.tmpl", "ticker.md.tmpl"])
def test_the_shipped_templates_exist(name: str) -> None:
    assert (catalog.TEMPLATES_DIR / name).is_file()


# --- read_toml ----------------------------------------------------------------------------------


@pytest.fixture
def config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(catalog, "CONFIG_DIR", tmp_path)
    return tmp_path


def test_read_toml_parses_a_file(config: Path) -> None:
    (config / "x.toml").write_text('[section]\nkey = "value"\nnumber = 3\n', encoding="utf-8")
    assert catalog.read_toml("x.toml") == {"section": {"key": "value", "number": 3}}


def test_read_toml_reads_a_file_in_a_subfolder(config: Path) -> None:
    (config / "sub").mkdir()
    (config / "sub" / "y.toml").write_text("a = 1\n", encoding="utf-8")
    assert catalog.read_toml("sub/y.toml") == {"a": 1}


def test_read_toml_reads_text_as_utf_8(config: Path) -> None:
    (config / "u.toml").write_text('name = "£ € ₹"\n', encoding="utf-8")
    assert catalog.read_toml("u.toml") == {"name": "£ € ₹"}


def test_read_toml_reads_a_file_once(config: Path) -> None:
    path = config / "x.toml"
    path.write_text("a = 1\n", encoding="utf-8")
    first = catalog.read_toml("x.toml")
    path.write_text("a = 2\n", encoding="utf-8")
    assert catalog.read_toml("x.toml") is first
    assert catalog.read_toml("x.toml") == {"a": 1}


def test_read_toml_reads_again_after_the_cache_is_cleared(config: Path) -> None:
    path = config / "x.toml"
    path.write_text("a = 1\n", encoding="utf-8")
    catalog.read_toml("x.toml")
    path.write_text("a = 2\n", encoding="utf-8")
    catalog.read_toml.cache_clear()
    assert catalog.read_toml("x.toml") == {"a": 2}


def test_read_toml_of_a_missing_file_raises(config: Path) -> None:
    with pytest.raises(FileNotFoundError):
        catalog.read_toml("missing.toml")


def test_read_toml_of_a_broken_file_raises(config: Path) -> None:
    (config / "bad.toml").write_text("this is = = not toml", encoding="utf-8")
    with pytest.raises(tomllib.TOMLDecodeError):
        catalog.read_toml("bad.toml")


# --- get ----------------------------------------------------------------------------------------


def test_get_returns_the_entries_as_dicts(config: Path) -> None:
    (config / "c.toml").write_text(
        '[[things]]\ncode = "a"\nname = "A"\n\n[[things]]\ncode = "b"\nname = "B"\n',
        encoding="utf-8",
    )
    assert catalog.get("things", file="c.toml") == (
        {"code": "a", "name": "A"},
        {"code": "b", "name": "B"},
    )


def test_get_builds_a_model_from_each_entry(config: Path) -> None:
    (config / "c.toml").write_text('[[things]]\ncode = "a"\nname = "A"\n', encoding="utf-8")
    assert catalog.get("things", Item, "c.toml") == (Item("a", "A"),)


def test_get_returns_a_tuple_in_file_order(config: Path) -> None:
    body = "".join(f'[[things]]\ncode = "{c}"\nname = "{c}"\n\n' for c in "zam")
    (config / "c.toml").write_text(body, encoding="utf-8")
    result = catalog.get("things", Item, "c.toml")
    assert isinstance(result, tuple)
    assert [i.code for i in result] == ["z", "a", "m"]


def test_get_defaults_to_the_choices_file() -> None:
    assert [c["code"] for c in catalog.get("currencies")] == ["GBP", "USD", "EUR", "INR"]


def test_get_of_a_missing_section_raises(config: Path) -> None:
    (config / "c.toml").write_text("[[things]]\n", encoding="utf-8")
    with pytest.raises(KeyError):
        catalog.get("nothing", file="c.toml")


def test_get_with_the_wrong_fields_raises(config: Path) -> None:
    (config / "c.toml").write_text('[[things]]\ncode = "a"\n', encoding="utf-8")
    with pytest.raises(TypeError):
        catalog.get("things", Item, "c.toml")


# --- section ------------------------------------------------------------------------------------


def test_section_returns_one_table(config: Path) -> None:
    (config / "l.toml").write_text("[limits]\nname = 100\nicon = 50\n", encoding="utf-8")
    assert catalog.section("limits", "l.toml") == {"name": 100, "icon": 50}


def test_section_defaults_to_the_limits_file() -> None:
    assert catalog.section("live_refresh_minutes") == {"min": 1, "max": 60}


def test_section_reads_other_shipped_files() -> None:
    assert catalog.section("isin", catalog.ISIN)["issue_label"] == "isin-missing"
    assert catalog.section("market_ttl_seconds", catalog.CACHES)["news"] == 900


def test_section_of_a_missing_table_raises(config: Path) -> None:
    (config / "l.toml").write_text("[a]\nx = 1\n", encoding="utf-8")
    with pytest.raises(KeyError):
        catalog.section("b", "l.toml")


# --- data files ---------------------------------------------------------------------------------


@pytest.fixture
def data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(catalog, "DATA_DIR", tmp_path)
    return tmp_path


def test_path_points_into_the_data_folder(data: Path) -> None:
    assert catalog.path("x.json") == data / "x.json"


def test_read_text_returns_the_text(data: Path) -> None:
    (data / "t.txt").write_text("héllo\nworld", encoding="utf-8")
    assert catalog.read_text("t.txt") == "héllo\nworld"


def test_read_text_of_a_missing_file_raises(data: Path) -> None:
    with pytest.raises(FileNotFoundError):
        catalog.read_text("missing.txt")


def test_read_json_parses_a_file(data: Path) -> None:
    (data / "d.json").write_text('{"a": [1, 2], "b": null}', encoding="utf-8")
    assert catalog.read_json("d.json") == {"a": [1, 2], "b": None}


def test_read_json_reads_a_file_once(data: Path) -> None:
    path = data / "d.json"
    path.write_text("[1]", encoding="utf-8")
    first = catalog.read_json("d.json")
    path.write_text("[2]", encoding="utf-8")
    assert catalog.read_json("d.json") is first


def test_read_json_of_a_broken_file_raises(data: Path) -> None:
    (data / "bad.json").write_text("{nope", encoding="utf-8")
    with pytest.raises(ValueError, match="Expecting"):
        catalog.read_json("bad.json")


# --- templates ----------------------------------------------------------------------------------


def test_read_template_returns_the_text(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(catalog, "TEMPLATES_DIR", tmp_path)
    (tmp_path / "t.tmpl").write_text("Hello {name}\n", encoding="utf-8")
    assert catalog.read_template("t.tmpl") == "Hello {name}\n"


def test_read_template_is_not_cached(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(catalog, "TEMPLATES_DIR", tmp_path)
    (tmp_path / "t.tmpl").write_text("one", encoding="utf-8")
    assert catalog.read_template("t.tmpl") == "one"
    (tmp_path / "t.tmpl").write_text("two", encoding="utf-8")
    assert catalog.read_template("t.tmpl") == "two"


def test_the_shipped_isin_template_has_its_fields() -> None:
    text = catalog.read_template("isin.md.tmpl")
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
    text = catalog.read_template("ticker.md.tmpl")
    assert "{symbol}" in text
    assert "{instrument_type}" in text


def test_read_template_of_a_missing_file_raises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(catalog, "TEMPLATES_DIR", tmp_path)
    with pytest.raises(FileNotFoundError):
        catalog.read_template("missing.tmpl")


# --- the shipped catalogue ----------------------------------------------------------------------


def test_the_limits_are_whole_positive_numbers() -> None:
    for name in ("account_limits", "pie_limits", "holding_limits", "market_limits"):
        values = catalog.section(name).values()
        assert values
        assert all(isinstance(v, int) and v > 0 for v in values)


def test_every_cache_time_is_a_positive_number_of_seconds() -> None:
    ttls = catalog.section("market_ttl_seconds", catalog.CACHES)
    assert set(ttls) == {
        "search",
        "details",
        "profile",
        "fundamentals",
        "history",
        "news",
        "events",
        "dividends",
        "market_open",
        "icon",
    }
    assert all(isinstance(v, int) and v > 0 for v in ttls.values())


@pytest.mark.parametrize(
    ("file", "section"),
    [
        (catalog.TICKERS, "tickers"),
        (catalog.FUND_FAMILIES, "fund_families"),
        (catalog.INDEX_PROVIDERS, "index_providers"),
    ],
)
def test_every_community_list_is_configured_the_same_way(file: str, section: str) -> None:
    settings = catalog.section(section, file)
    assert settings["community_url"].startswith("https://")
    assert settings["config_dir"] == "Config"
    assert settings["cache_file"].endswith(".json")
    assert settings["max_list_bytes"] > 0
    assert settings["fetch_timeout"] > 0

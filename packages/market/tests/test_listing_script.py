import importlib.util
import tomllib
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "listing.py"


@pytest.fixture
def listing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location("listing_script", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "OUTPUT", tmp_path)
    return module


def _row(
    symbol: str, name: str, exchange: str, currency: str, region: str = "us"
) -> dict[str, str]:
    return {
        "symbol": symbol,
        "name": name,
        "type": "EQUITY",
        "exchange": exchange,
        "region": region,
        "currency": currency,
    }


def test_a_file_has_a_group_per_exchange_and_currency_sorted_by_symbol(
    listing: ModuleType,
) -> None:
    text = listing.render(
        "us",
        "US stocks.",
        [
            _row("MSFT", "Microsoft", "NMS", "USD"),
            _row("AAPL", "Apple", "NMS", "USD"),
            _row("IBM", "IBM", "NYQ", "USD"),
            _row("AAPL", "Apple again", "NMS", "USD"),
        ],
    )
    data = tomllib.loads(text)

    assert data["region"] == "us"
    assert data["type"] == "EQUITY"
    groups = {
        group["exchange"]: [row["symbol"] for row in group["listings"]] for group in data["group"]
    }
    assert groups == {"NMS": ["AAPL", "MSFT"], "NYQ": ["IBM"]}


def test_a_file_spanning_countries_names_each_groups_country(listing: ModuleType) -> None:
    rows = [
        _row("SAP.DE", "SAP", "GER", "EUR", "de"),
        _row("MC.PA", "LVMH", "PAR", "EUR", "fr"),
    ]

    data = tomllib.loads(listing.render("europe", "Europe.", rows))

    assert sorted(group["region"] for group in data["group"]) == ["de", "fr"]


def test_names_with_quotes_and_accents_survive(listing: ModuleType) -> None:
    name = 'Société "Générale" \\ Co'

    data = tomllib.loads(listing.render("europe", "Europe.", [_row("X", name, "PAR", "EUR", "fr")]))

    assert data["group"][0]["listings"][0]["name"] == name


def test_regions_and_types_ignore_case_and_all_means_every_one(listing: ModuleType) -> None:
    allowed = ["global", "us", "uk"]

    assert listing.choices(["US", "Global"], allowed, "region") == ["global", "us"]
    assert listing.choices(["ALL"], allowed, "region") == allowed
    with pytest.raises(SystemExit, match="unknown region: mars"):
        listing.choices(["mars"], allowed, "region")


def test_each_country_goes_in_its_regions_folder(listing: ModuleType) -> None:
    assert listing.folder_of("us") == ("us", "us")
    assert listing.folder_of("gb") == ("uk", "gb")
    assert listing.folder_of("de") == ("europe", "europe")
    assert listing.folder_of("eu") == ("europe", "europe")
    assert listing.folder_of("jp") == ("asia-pacific", "asia-pacific")
    assert listing.folder_of("global") == ("global", "global")
    with pytest.raises(SystemExit):
        listing.folder_of("zz")


def test_indexes_are_written_under_their_country_and_stale_files_removed(
    listing: ModuleType, tmp_path: Path
) -> None:
    (tmp_path / "global").mkdir()
    stale = tmp_path / "global" / "indexes.toml"
    stale.write_text('region = "global"\n', encoding="utf-8")

    listing.build_curated({"us", "uk", "global"}, {"INDEX"})

    us = tomllib.loads((tmp_path / "us" / "indexes.toml").read_text(encoding="utf-8"))
    uk = tomllib.loads((tmp_path / "uk" / "indexes.toml").read_text(encoding="utf-8"))
    assert "S&P 500" in {row["name"] for group in us["group"] for row in group["listings"]}
    assert {row["name"] for group in uk["group"] for row in group["listings"]} == {
        "FTSE 100",
        "FTSE 250",
    }
    assert not stale.exists()


def test_only_the_requested_types_are_written(listing: ModuleType, tmp_path: Path) -> None:
    listing.build_curated({"us", "global"}, {"CRYPTOCURRENCY"})

    assert (tmp_path / "global" / "crypto.toml").is_file()
    assert not (tmp_path / "us").exists()
    assert not (tmp_path / "global" / "currencies.toml").exists()

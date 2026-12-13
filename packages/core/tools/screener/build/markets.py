"""The markets whose stocks, ETFs and funds are screened, grouped into the shipped folders."""

from typing import NamedTuple


class Market(NamedTuple):
    """One country's Yahoo exchanges, and how many of each kind to keep, largest first."""

    exchanges: list[str]
    stocks: int = 0
    etfs: int = 0
    funds: int = 0
    fund_exchanges: list[str] | None = None  # where the funds are listed, if not on ``exchanges``


UK = {"gb": Market(["LSE"], 800, 800, 1000)}
EUROPE = {
    "de": Market(["GER"], 500, 400, 500, ["FRA"]),
    "fr": Market(["PAR"], 400, 200),
    "nl": Market(["AMS"], 200, 100, 100),
    "es": Market(["MCE"], 150, 50),
    "it": Market(["MIL"], 250, 200, 60),
    "ch": Market(["EBS"], 250, 150, 400),
    "se": Market(["STO"], 400, 50),
    "no": Market(["OSL"], 250, 20),
    "dk": Market(["CPH"], 200, 20),
    "fi": Market(["HEL"], 200, 20),
    "be": Market(["BRU"], 150, 20),
    "at": Market(["VIE"], 100),
    "ie": Market(["ISE"], 80),
    "pt": Market(["LIS"], 60),
}
AMERICAS = {
    "ca": Market(["TOR"], 600, 300, 800),
    "mx": Market(["MEX"], 100, 40),
    "br": Market(["SAO"], 300, 50, 300),
    "ar": Market(["BUE"], 60),
    "cl": Market(["SGO"], 100),
    "co": Market(["BVC"], 40),
}
ASIA_PACIFIC = {
    "jp": Market(["JPX"], 800, 300, 500),
    "hk": Market(["HKG"], 600, 150, 300),
    "cn": Market(["SHH", "SHZ"], 800, 200),
    "in": Market(["NSI"], 800, 100),
    "au": Market(["ASX"], 600, 200),
    "nz": Market(["NZE"], 100),
    "kr": Market(["KSC", "KOE"], 500, 300),
    "tw": Market(["TAI", "TWO"], 500, 150),
    "sg": Market(["SES"], 150, 50),
    "my": Market(["KLS"], 200),
    "id": Market(["JKT"], 250),
    "th": Market(["SET"], 250),
    "ph": Market(["PHP"], 100),
    "vn": Market(["VSE"], 150),
    "pk": Market(["KAR"], 80),
    "lk": Market(["CSE"], 60),
}
MIDDLE_EAST_AFRICA = {
    "il": Market(["TLV"], 200, 0, 17),
    "sa": Market(["SAU"], 200),
    "ae": Market(["DFM"], 80),
    "qa": Market(["DOH"], 50),
    "kw": Market(["KUW"], 100),
    "za": Market(["JNB"], 250, 50, 150),
    "tr": Market(["IST"], 250),
    "eg": Market(["CAI"], 60),
}
# folder -> (the file's region label, its countries, a description)
AREAS = {
    "uk": ("gb", UK, "London Stock Exchange"),
    "europe": ("europe", EUROPE, "European"),
    "americas": ("americas", AMERICAS, "Americas (outside the US)"),
    "asia-pacific": ("asia-pacific", ASIA_PACIFIC, "Asia-Pacific"),
    "middle-east-africa": ("middle-east-africa", MIDDLE_EAST_AFRICA, "Middle East and African"),
}
# A file whose label is one of these spans several countries, so each group names its own.
MULTI_COUNTRY = {"europe", "americas", "asia-pacific", "middle-east-africa"}


def folder_of(country: str) -> tuple[str, str]:
    """Return the folder a country's listings go in, and the region label of its files."""
    if country == "global":
        return "global", "global"
    if country == "us":
        return "us", "us"
    if country == "eu":
        return "europe", "europe"
    for folder, (label, markets, _) in AREAS.items():
        if country in markets:
            return folder, label
    raise SystemExit(f"no folder for the region {country!r}")

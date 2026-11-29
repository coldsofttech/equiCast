"""Websites of the fund families behind ETFs, which Yahoo Finance gives no website for."""

import re

# Lowercase keywords of the fund family name Yahoo reports, e.g. ``Vanguard Group (Ireland)``.
# Longer, more specific keywords come first so that they win over a shorter one they contain.
_FAMILIES: tuple[tuple[str, str], ...] = (
    ("vanguard", "https://www.vanguard.com"),
    ("ishares", "https://www.ishares.com"),
    ("blackrock", "https://www.blackrock.com"),
    ("state street", "https://www.ssga.com"),
    ("spdr", "https://www.ssga.com"),
    ("invesco", "https://www.invesco.com"),
    ("amundi", "https://www.amundi.com"),
    ("lyxor", "https://www.amundietf.com"),
    ("xtrackers", "https://etf.dws.com"),
    ("dws", "https://etf.dws.com"),
    ("wisdomtree", "https://www.wisdomtree.com"),
    ("vaneck", "https://www.vaneck.com"),
    ("charles schwab", "https://www.schwabassetmanagement.com"),
    ("schwab", "https://www.schwabassetmanagement.com"),
    ("fidelity", "https://www.fidelity.com"),
    ("ubs", "https://www.ubs.com"),
    ("hsbc", "https://www.assetmanagement.hsbc.com"),
    ("legal & general", "https://www.lgim.com"),
    ("l&g", "https://www.lgim.com"),
    ("ark invest", "https://www.ark-funds.com"),
    ("global x", "https://www.globalxetfs.com"),
    ("first trust", "https://www.ftportfolios.com"),
    ("proshares", "https://www.proshares.com"),
    ("direxion", "https://www.direxion.com"),
    ("jpmorgan", "https://am.jpmorgan.com"),
    ("j.p. morgan", "https://am.jpmorgan.com"),
    ("goldman sachs", "https://www.gsam.com"),
    ("franklin", "https://www.franklintempleton.com"),
    ("pimco", "https://www.pimco.com"),
    ("t. rowe price", "https://www.troweprice.com"),
    ("dimensional", "https://www.dimensional.com"),
    ("alpha architect", "https://alphaarchitect.com"),
    ("graniteshares", "https://graniteshares.com"),
    ("sprott", "https://sprott.com"),
    ("tidal", "https://www.tidaletfs.com"),
    ("bnp paribas", "https://www.bnpparibas-am.com"),
    ("deka", "https://www.deka-etf.de"),
    ("ossiam", "https://www.ossiam.com"),
    ("sg issuer", "https://www.societegenerale.com"),
    ("tabula", "https://www.tabulaim.com"),
    ("hanetf", "https://hanetf.com"),
    ("21shares", "https://21shares.com"),
    ("coinshares", "https://coinshares.com"),
    ("jupiter", "https://www.jupiteram.com"),
)


def fund_family_website(*names: str) -> str:
    """Return the website of the fund family named in the first name that matches, or ``""``.

    Pass the fund family Yahoo reports first, then the fund's own name as a fallback.
    """
    for name in names:
        lowered = name.lower()
        for keyword, website in _FAMILIES:
            if re.search(rf"\b{re.escape(keyword)}", lowered):
                return website
    return ""

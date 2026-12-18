"""Tests that the instrument routers are mounted together under one prefix."""

from fastapi import FastAPI

from equicast_api._routers._v1._market._instruments import router


def test_every_instrument_route_is_mounted_once_under_the_prefix() -> None:
    app = FastAPI()
    app.include_router(router)
    paths = sorted(app.openapi()["paths"])
    assert paths == sorted(
        ["/instruments"]
        + [
            f"/instruments/{{symbol}}{suffix}"
            for suffix in (
                "",
                "/cagr",
                "/close",
                "/dividends",
                "/events",
                "/history",
                "/holdings",
                "/intraday",
                "/live",
                "/market-status",
                "/news",
                "/pressure",
                "/profile",
                "/risk",
                "/stats",
            )
        ]
    )

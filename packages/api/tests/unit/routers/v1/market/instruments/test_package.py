"""Tests that the instrument routers are mounted together under one prefix."""

from fastapi import FastAPI

from equicast_api.routers.v1.market.instruments import router


def test_every_instrument_route_is_mounted_once_under_the_prefix() -> None:
    app = FastAPI()
    app.include_router(router)
    paths = sorted(app.openapi()["paths"])
    assert paths == sorted(
        f"/instruments/{{symbol}}{suffix}"
        for suffix in (
            "",
            "/cagr",
            "/dividends",
            "/events",
            "/history",
            "/intraday",
            "/live",
            "/market-status",
            "/news",
            "/pressure",
            "/profile",
            "/stats",
        )
    )

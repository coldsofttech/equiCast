"""The figures behind the Pro heatmap."""

from fastapi import APIRouter, HTTPException, status

from equicast_api._routers._v1._market._common import Market
from equicast_api._schemas._v1._heatmap import HeatmapRequest, HeatmapResponse

router = APIRouter()


@router.post(
    "/heatmap-insights",
    summary="Get the Pro heatmap figures",
    responses={status.HTTP_403_FORBIDDEN: {"description": "Needs the Pro heatmap add-on."}},
)
def get_heatmap_insights(market: Market, body: HeatmapRequest) -> HeatmapResponse:
    """Return each holding's sector, industry, risk level and day, month and year price return."""
    from functools import cache

    from equicast import heatmap_insights

    from equicast_api._routers._v1._risk_rating import _risk_with_beta

    details_of = cache(market.details)  # facts and risk both ask for it, so ask the vendor once

    def facts(symbol: str) -> dict[str, str]:
        details = details_of(symbol)
        profile = market.profile(symbol)
        return {
            "quote_type": details.quote_type if details else "",
            "sector": profile.sector if profile else "",
            "industry": profile.industry if profile else "",
        }

    def risk_level(symbol: str) -> int | None:
        details = details_of(symbol)
        if details is None:
            return None
        return _risk_with_beta(market, details).level

    symbols = list(dict.fromkeys(body.symbols))
    found = heatmap_insights(symbols, facts, market.history, risk_level)
    if found is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="needs the Pro heatmap add-on")
    return HeatmapResponse.model_validate({"items": found})

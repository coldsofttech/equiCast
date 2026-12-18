"""Shared by the auth and user routes: error descriptions and the user response."""

from typing import TYPE_CHECKING, Any

from fastapi import status

from equicast_api import _market_sync
from equicast_api._schemas._v1 import UserResponse

if TYPE_CHECKING:
    from equicast import User

UNAUTHORIZED: dict[int | str, dict[str, Any]] = {
    status.HTTP_401_UNAUTHORIZED: {"description": "Invalid username or password."}
}

SIGNED_IN: dict[int | str, dict[str, Any]] = {
    status.HTTP_401_UNAUTHORIZED: {"description": "Not signed in, or the session has expired."}
}

REGISTER_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_409_CONFLICT: {"description": "Username is already taken."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid username or password."},
}


def picture_data_url(picture: bytes | None, picture_type: str | None) -> str | None:
    import base64

    if picture is None:
        return None
    return f"data:{picture_type};base64,{base64.b64encode(picture).decode('ascii')}"


def decode_picture(data_url: str | None) -> tuple[bytes | None, str | None]:
    import base64
    import binascii

    if data_url is None:
        return None, None
    header, _, payload = data_url.partition(",")
    if not header.startswith("data:") or not header.endswith(";base64"):
        raise ValueError("picture must be a base64 data URL")
    try:
        return base64.b64decode(payload, validate=True), header[5:-7]
    except binascii.Error:
        raise ValueError("picture is not valid base64") from None


def user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
        picture=picture_data_url(user.picture, user.picture_type),
        currency=user.currency,
        transaction_type=user.transaction_type,
        tax_residency=user.tax_residency,
        income_tax_band=user.income_tax_band,
        news_days=user.news_days,
        market_provider=user.market_provider,
        live_refresh_minutes=_market_sync.refresh_minutes() or user.live_refresh_minutes,
        default_period=user.default_period,
        screener_show_all=user.screener_show_all,
        risk_view=user.risk_view,
        page_size=user.page_size,
        holding_card_style=user.holding_card_style,
        dashboard_accounts_sort=user.dashboard_accounts_sort,
        dashboard_goals_sort=user.dashboard_goals_sort,
    )

"""The signed-in user's profile and settings, served under ``/api/v1/users/me``."""

from fastapi import APIRouter, HTTPException, status

from equicast_api._routers._v1._users._common import (
    REGISTER_ERRORS,
    SIGNED_IN,
    decode_picture,
    user_response,
)
from equicast_api._schemas._v1 import ProfileUpdate, SettingsUpdate, UserResponse
from equicast_api._sessions import CurrentSession

router = APIRouter(prefix="/users/me", tags=["users"])


@router.put(
    "/profile",
    summary="Update the profile",
    responses={**SIGNED_IN, **REGISTER_ERRORS},
)
def update_profile(body: ProfileUpdate, session: CurrentSession) -> UserResponse:
    """Change the names, username and picture of the signed-in account."""
    from equicast import UserExistsError

    try:
        picture, picture_type = decode_picture(body.picture)
        user = session.profile.update(
            body.username, body.first_name, body.last_name, picture, picture_type
        )
    except UserExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return user_response(user)


@router.put(
    "/settings",
    summary="Update the settings",
    responses={
        **SIGNED_IN,
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": (
                "Unsupported choice, or a new transaction type while an account holds shares."
            )
        },
    },
)
def update_settings(body: SettingsUpdate, session: CurrentSession) -> UserResponse:
    """Change the currency, transaction type and tax details of the signed-in account.

    The transaction type cannot change while any of the user's accounts, or a pie in one, holds
    shares.
    """
    import warnings

    from equicast import GeneralSettings, MarketSettings

    with warnings.catch_warnings():
        # The per-user refresh setting is deprecated, but the stored settings still carry it.
        warnings.simplefilter("ignore", DeprecationWarning)
        refresh_minutes = body.live_refresh_minutes
    try:
        user = session.profile.update_settings(
            GeneralSettings(
                body.currency,
                body.transaction_type,
                body.tax_residency,
                body.income_tax_band,
                body.page_size,
                body.holding_card_style,
                body.dashboard_accounts_sort,
                body.dashboard_goals_sort,
            ),
            MarketSettings(
                body.market_provider,
                body.news_days,
                body.default_period,
                refresh_minutes,
                body.screener_show_all,
                body.risk_view,
            ),
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return user_response(user)

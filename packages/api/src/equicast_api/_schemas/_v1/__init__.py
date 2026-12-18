"""Models for version 1 of the API."""

from typing import TYPE_CHECKING, Any

from equicast_api._schemas._v1._exports import _MODULE_OF

if TYPE_CHECKING:
    # isort: off
    from equicast_api._schemas._v1._auth import (
        AuthStatusResponse as AuthStatusResponse,
        Credentials as Credentials,
        LoginResponse as LoginResponse,
        PasswordReset as PasswordReset,
        ProfileTile as ProfileTile,
        RecoveryCheck as RecoveryCheck,
        RecoveryChoice as RecoveryChoice,
        RecoveryPromptResponse as RecoveryPromptResponse,
        RecoveryQuestionsResponse as RecoveryQuestionsResponse,
        Registration as Registration,
    )
    from equicast_api._schemas._v1._market import (
        InstrumentResponse as InstrumentResponse,
    )
    from equicast_api._schemas._v1._market._instruments._events import (
        DividendResponse as DividendResponse,
        DividendsResponse as DividendsResponse,
        EarningsEventResponse as EarningsEventResponse,
        EventResponse as EventResponse,
        EventsResponse as EventsResponse,
        RatingEventResponse as RatingEventResponse,
        SplitEventResponse as SplitEventResponse,
    )
    from equicast_api._schemas._v1._market._instruments._holdings import (
        AssetAllocationResponse as AssetAllocationResponse,
        FundHoldingResponse as FundHoldingResponse,
        FundHoldingsResponse as FundHoldingsResponse,
        FundSectorWeightResponse as FundSectorWeightResponse,
    )
    from equicast_api._schemas._v1._market._instruments._instrument import (
        InstrumentBatchResponse as InstrumentBatchResponse,
        InstrumentDetailsResponse as InstrumentDetailsResponse,
        OfficerResponse as OfficerResponse,
        ProfileResponse as ProfileResponse,
    )
    from equicast_api._schemas._v1._market._instruments._metrics import (
        CagrResponse as CagrResponse,
        PressureResponse as PressureResponse,
        RangeResponse as RangeResponse,
        StatsResponse as StatsResponse,
    )
    from equicast_api._schemas._v1._market._instruments._news import (
        NewsArticleResponse as NewsArticleResponse,
        NewsResponse as NewsResponse,
    )
    from equicast_api._schemas._v1._market._instruments._price import (
        CloseResponse as CloseResponse,
        HistoryResponse as HistoryResponse,
        IntradayResponse as IntradayResponse,
        LiveQuoteResponse as LiveQuoteResponse,
        MarketStatusResponse as MarketStatusResponse,
    )
    from equicast_api._schemas._v1._market._sync import (
        MarketSyncStatusResponse as MarketSyncStatusResponse,
        RefreshMinutesRequest as RefreshMinutesRequest,
    )
    from equicast_api._schemas._v1._market._screener import (
        ExchangeResponse as ExchangeResponse,
        GroupResponse as GroupResponse,
        RefreshModeRequest as RefreshModeRequest,
        ScreenerResponse as ScreenerResponse,
        ScreenerRowResponse as ScreenerRowResponse,
        ScreenerStatusResponse as ScreenerStatusResponse,
        ThreadsRequest as ThreadsRequest,
        TickerRequestResponse as TickerRequestResponse,
    )
    from equicast_api._schemas._v1._market._scope import (
        ScopeFieldResponse as ScopeFieldResponse,
        ScopeImpactResponse as ScopeImpactResponse,
        ScopeOptionsResponse as ScopeOptionsResponse,
        ScopeRequest as ScopeRequest,
        ScopeResponse as ScopeResponse,
        ScopeRuleModel as ScopeRuleModel,
        ScopeValueResponse as ScopeValueResponse,
    )
    from equicast_api._schemas._v1._settings import (
        ChoiceResponse as ChoiceResponse,
        CurrencyResponse as CurrencyResponse,
        IncomeTaxBandResponse as IncomeTaxBandResponse,
        NewsWindowResponse as NewsWindowResponse,
        SettingsOptionsResponse as SettingsOptionsResponse,
    )
    from equicast_api._schemas._v1._users._password import (
        PasswordChange as PasswordChange,
    )
    from equicast_api._schemas._v1._users._recovery import (
        RecoveryStatusResponse as RecoveryStatusResponse,
        RecoveryUpdate as RecoveryUpdate,
    )
    from equicast_api._schemas._v1._users._settings import (
        SettingsUpdate as SettingsUpdate,
    )
    from equicast_api._schemas._v1._users._ticker_mappings import (
        TickerMappingResponse as TickerMappingResponse,
        TickerMappingUpdate as TickerMappingUpdate,
    )
    from equicast_api._schemas._v1._users._users import (
        AccountDelete as AccountDelete,
        ProfileUpdate as ProfileUpdate,
        UserResponse as UserResponse,
    )
    from equicast_api._schemas._v1._users._accounts._accounts import (
        AccountCreate as AccountCreate,
        AccountDetailResponse as AccountDetailResponse,
        AccountInfoResponse as AccountInfoResponse,
        AccountPageResponse as AccountPageResponse,
        AccountResponse as AccountResponse,
        AccountTotalsResponse as AccountTotalsResponse,
    )
    from equicast_api._schemas._v1._users._accounts._holdings import (
        HoldingCreate as HoldingCreate,
        HoldingQuantityResponse as HoldingQuantityResponse,
        HoldingResponse as HoldingResponse,
    )
    from equicast_api._schemas._v1._users._accounts._imports import (
        ImportCommit as ImportCommit,
        ImportCommitResponse as ImportCommitResponse,
        ImportCorporateActionResponse as ImportCorporateActionResponse,
        ImportInstrumentResponse as ImportInstrumentResponse,
        ImportInvalidRowResponse as ImportInvalidRowResponse,
        ImportPieResponse as ImportPieResponse,
        ImportPositionResponse as ImportPositionResponse,
        ImportPreviewRequest as ImportPreviewRequest,
        ImportPreviewResponse as ImportPreviewResponse,
        ImportProgressResponse as ImportProgressResponse,
        ImportRemap as ImportRemap,
        ImportRunHoldingResponse as ImportRunHoldingResponse,
        ImportRunPage as ImportRunPage,
        ImportRunResponse as ImportRunResponse,
        ImportRunTradeResponse as ImportRunTradeResponse,
        ImportTradeResponse as ImportTradeResponse,
    )
    from equicast_api._schemas._v1._risk import (
        PortfolioRiskResponse as PortfolioRiskResponse,
        RiskCompositionResponse as RiskCompositionResponse,
        RiskContributorResponse as RiskContributorResponse,
        RiskResponse as RiskResponse,
        RiskWindowResponse as RiskWindowResponse,
        UnratedHoldingResponse as UnratedHoldingResponse,
    )
    from equicast_api._schemas._v1._users._accounts._concentration import (
        ConcentrationResponse as ConcentrationResponse,
    )
    from equicast_api._schemas._v1._users._accounts._insights import (
        ContributionResponse as ContributionResponse,
        SectorContributorsResponse as SectorContributorsResponse,
    )
    from equicast_api._schemas._v1._users._accounts._allocation import (
        AllocationResponse as AllocationResponse,
        CoverageResponse as CoverageResponse,
        IndustrySectionResponse as IndustrySectionResponse,
        SectorAllocationResponse as SectorAllocationResponse,
        SectorWeightResponse as SectorWeightResponse,
        UnclassifiedResponse as UnclassifiedResponse,
        WeightResponse as WeightResponse,
    )
    from equicast_api._schemas._v1._users._accounts._account_metrics import (
        AccountMetricDetailsResponse as AccountMetricDetailsResponse,
        AccountMetricsResponse as AccountMetricsResponse,
        MarkResponse as MarkResponse,
    )
    from equicast_api._schemas._v1._users._accounts._pie_history import (
        AccountHistoryResponse as AccountHistoryResponse,
        AccountIntradayResponse as AccountIntradayResponse,
        AccountTodayResponse as AccountTodayResponse,
        PieHistoryResponse as PieHistoryResponse,
        PieIntradayResponse as PieIntradayResponse,
        PieSummaryResponse as PieSummaryResponse,
        PieTodayResponse as PieTodayResponse,
    )
    from equicast_api._schemas._v1._users._accounts._pies import (
        PieAllocation as PieAllocation,
        PieAllocationsReplace as PieAllocationsReplace,
        PieCreate as PieCreate,
        PieHoldingResponse as PieHoldingResponse,
        PieMove as PieMove,
        PieResponse as PieResponse,
        PieUpdate as PieUpdate,
    )
    from equicast_api._schemas._v1._whoami import (
        WhoAmIResponse as WhoAmIResponse,
    )
    # isort: on

# Each model is imported from its module on first use, so importing the package loads none of them.
__all__ = sorted(_MODULE_OF)


def __getattr__(name: str) -> Any:
    from importlib import import_module

    module = _MODULE_OF.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module), name)
    globals()[name] = value
    return value

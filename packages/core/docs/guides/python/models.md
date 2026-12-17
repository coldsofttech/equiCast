# Models

Every type is a frozen dataclass from `equicast.models`. Types from the other packages are
described in their own guides.

## Core types

| Type | Fields |
|---|---|
| `User` | `id`, `username`, `first_name=""`, `last_name=""`, `picture=None`, `picture_type=None`, `currency="GBP"`, `transaction_type="average_cost"`, `tax_residency="UK"`, `income_tax_band="basic"`, `news_days=30`, `live_refresh_minutes=5`, `default_period="MAX"`, `market_provider="yahoo_finance"`, `screener_show_all=False`, `risk_view="single"`, `page_size=25`, `holding_card_style="normal"` |
| `UserProfile` | `username`, `picture=None`, `picture_type=None`: what a sign-in screen shows before anyone is logged in |
| `Account` | `id`, `user_id`, `name`, `account_type`, `description=""`, `vendor=""`, `icon=None` |
| `Holding` | `id`, `account_id`, `ticker`, `name`, `exchange`, `instrument_type`, `website`, `quantity`, `average_price`, `currency` |
| `Pie` | `id`, `account_id`, `name`, `description=""`, `icon=None` |
| `PieHolding` | `id`, `pie_id`, `symbol`, `target_pct`, `quantity`, `average_price`, `price`, `value`, `actual_pct`, `drift_pct` (the last four are `None` when no price is known) |
| `Transaction` | `id`, `ticker`, `trade_date`, `side`, `quantity`, `price`, `currency`, `cost_price`, `pie_id=0`, `pie_name=""`, `fx_rate`, `edited_at`, `original`, `opening=False`, `balance`, `realised` |
| `Goal` | `id`, `name`, `purpose`, `custom_purpose`, `description`, `icon`, `target_amount`, `target_date`, `status` (`active`, `achieved` or `archived`), `achieved_at`, `position`, `created_at`, `updated_at`, `sources=()`; see [Goals](goals.md) |
| `GoalSource` | `share_type` (`percent` or `amount`), `share_value`, and one of `account_id` and `pie_id` |
| `GoalProgress` | `goal`, `current_value`, `percent`, `remaining`, `over`, `days_left`, `contributions`, `over_allocated`, `unpriced_count` |
| `GoalContribution` | `source`, `value` |
| `Watchlist` | `id`, `name`, `description`, `icon`, `position`, `is_default`, `pinned`, `created_at`, `updated_at`, `item_count=0`; see [Watchlists](watchlists.md) |
| `WatchlistItem` | `symbol`, `position`, `note`, `added_at`, `added_price=None`, `added_currency=None` |
| `TransactionOriginal` | `trade_date`, `side`, `quantity`, `price`, `fx_rate`: the trade before its first edit |
| `TransactionPage` | `total`, `items` |
| `GeneralSettings` | `currency="GBP"`, `transaction_type="average_cost"`, `tax_residency="UK"`, `income_tax_band="basic"`, `page_size=None` (one of `PAGE_SIZES`), `holding_card_style=None` (`"normal"` or `"slim"`). `None` keeps the stored choice |
| `MarketSettings` | `market_provider="yahoo_finance"`, `news_days=30`, `default_period="MAX"`, `live_refresh_minutes=5`, `screener_show_all=None`, `risk_view=None` (`"single"` or `"composition"`: how the risk of a pie or account is shown). `None` keeps the stored choice |
| `DividendPayment` | `date`, `amount`, `currency`, `converted`, `rate`: per share, with `amount` in `currency` (pounds, not pence) |
| `InstrumentStats` | `currency`, `price`, `market_cap`, `pe_ratio`, `beta`, `volatility`, `dividend_yield`, `dividend_rate`, `dividend_frequency`, `payout_ratio`, `forward_pe`, `peg_ratio`, `price_to_book`, `price_to_sales`, `ev_to_ebitda`, `trailing_eps`, `forward_eps`, `free_cash_flow_per_share`, `gross_margin`, `operating_margin`, `profit_margin`, `return_on_equity`, `return_on_assets`, `debt_to_equity`, `sharpe_ratio`, `max_drawdown`, `day`, `year`. Ratios are fractions and any figure may be `None` |
| `PriceRange` | `low`, `high` |
| `Valuation`, `Weight`, `SectorWeight`, `Point` | See [Valuation and allocation](valuation.md) |
| `ImportPreview`, `ImportResult`, `PlannedPosition`, `ImportInstrument`, `LedgerEntry`, `TradePlan` | See [Importing files](imports.md) |
| `ResolvedIsin`, `TickerMappingRow` | See [Market data, ISINs and community lists](market.md) |

`transaction_type` is `average_cost` or `per_transaction`; `side` is `BUY` or `SELL`.

## Re-exported types

| From | Types |
|---|---|
| [market models](market-models.md) | `Quote`, `Instrument`, `InstrumentDetails`, `Snapshot`, `PriceBar`, `IntradayBar`, `IntradaySeries`, `Dividend`, `NewsArticle`, `MarketEvent`, `EarningsEvent`, `RatingEvent`, `SplitEvent`, `CompanyProfile`, `Officer`, `Fundamentals`, `FundFacts`, `FundHoldings`, `FundHolding`, `SectorWeight`, `AssetAllocation` |
| [equicast.screener](screener.md) | `Listing`, `Scope`, `ScopeImpact`, `ScopeOptions`, `ScopeRule`, `ScreenFilter`, `ScreenerPage`, `ScreenerRow`, `SyncStatus` |
| [equicast.integrations](integrations.md) | `AveragePriceRow`, `TradeRow`, `InvalidRow`, `ParseResult`, `CorporateAction` |

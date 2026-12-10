"""Every table class, by the name of its table."""

from __future__ import annotations

from equicast._db.models import (
    AccountTable,
    AppSettingTable,
    HoldingTable,
    ImportBatchTable,
    ImportBatchTickerTable,
    ImportRunHoldingTable,
    ImportRunTable,
    IsinOverrideTable,
    PasswordHistoryTable,
    PieHoldingTable,
    PieTable,
    RecoveryAnswerTable,
    ScopeRuleTable,
    TickerMappingTable,
    TransactionEditTable,
    TransactionTable,
    UserTable,
    WatchlistItemTable,
    WatchlistTable,
)

TABLES = {
    "accounts": AccountTable,
    "app_settings": AppSettingTable,
    "holdings": HoldingTable,
    "import_batches": ImportBatchTable,
    "import_batch_tickers": ImportBatchTickerTable,
    "import_run_holdings": ImportRunHoldingTable,
    "import_runs": ImportRunTable,
    "isin_overrides": IsinOverrideTable,
    "password_history": PasswordHistoryTable,
    "pie_holdings": PieHoldingTable,
    "pies": PieTable,
    "recovery_answers": RecoveryAnswerTable,
    "scope_rules": ScopeRuleTable,
    "ticker_mappings": TickerMappingTable,
    "transaction_edits": TransactionEditTable,
    "transactions": TransactionTable,
    "users": UserTable,
    "watchlist_items": WatchlistItemTable,
    "watchlists": WatchlistTable,
}

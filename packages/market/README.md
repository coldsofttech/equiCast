# equicast-market

The vendor-neutral market data interface for equiCast: the `Instrument` model, the
`MarketDataProvider` protocol and `MarketDataError`. A data vendor is a submodule that provides a
`MarketDataProvider`, with its client library behind an extra. `equicast_market.providers.yfinance.YahooProvider`
needs `equicast-market[yfinance]`;
`equicast_market.cache.CachedProvider` wraps any provider with a disk cache (a day by default; `CacheTtls` sets how long each kind of answer is kept) and needs
`equicast-market[cache]`; Yahoo data is unofficial and may be delayed or change without notice.

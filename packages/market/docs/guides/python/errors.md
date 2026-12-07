# Errors

A vendor that can't be reached never leaks its own exception. You only need to know two types.

```text
Exception
└── MarketDataError     the vendor can't be reached or returned unusable data
    └── RateLimitError  the vendor refuses requests for now because there were too many
```

Both import from `equicast_market`. Because `RateLimitError` is a kind of `MarketDataError`,
catching `MarketDataError` covers both.

## Handling them

```python
from equicast_market import MarketDataError, RateLimitError

try:
    bars = provider.history("MSFT")
except RateLimitError:
    ...  # the vendor asked us to slow down; try again later
except MarketDataError as error:
    print(f"Could not get market data: {error}")
```

## What is not an error

- A symbol the vendor doesn't know gives `None` or an empty list.
- A figure the vendor doesn't report is `None`.
- A missing extra raises `ImportError` when you create the provider, not later.

Back to the [Python guide](../python.md).

# Goals

A goal is a target you are saving towards, funded by shares of your accounts and pies. Work with
goals through `session.goals`.

```python
from equicast import GoalSource

goal = session.goals.add(
    "House deposit",
    "buy_home",
    25000,
    target_date="2030-01-31",
    sources=[GoalSource("percent", 50, account_id=account.id)],
)
```

## Purposes

`buy_home`, `buy_car`, `holiday`, `emergency_fund`, `retirement`, `education`, `wedding` and
`other`, which needs a `custom_purpose`.

## Icon

`add` and `update` take an optional `icon`, a name of up to 100 characters that is stored with the
goal for your application to display. It defaults to `None`. `update` replaces all the details, so
pass the current `icon` again to keep it.

## Sources

Each source is an account or a pie, with a share:

- `percent`: that percentage of what it is worth, above 0 and at most 100.
- `amount`: a fixed sum in your currency, capped at what is there.

An account includes its pies, so a goal cannot use both an account and one of its pies. One account
or pie can fund several goals. Removing it removes it from every goal.

## Progress

`session.goals.progress(valuer)` returns a `GoalProgress` for every goal: current value, percentage
of the target, remaining or over, days left, what each source contributes, and which sources are
shared out past 100% across active goals. A holding with no price counts at what it cost.

## Status

An active goal whose value reaches the target is marked `achieved` when progress is worked out.

- `reopen` makes it active again. It is not marked achieved again until its value has dropped below
  the target and reached it once more, or you change the target.
- Changing the target of an achieved goal makes it active, to be judged against the new one.
- `archive` and `unarchive` put a goal away and bring it back.

Targets and fixed sums are in your currency and are not converted if you change it.

## Not included

Dividends do not count towards progress yet. There are no forecasts, notifications, cash savings or
manual contributions.

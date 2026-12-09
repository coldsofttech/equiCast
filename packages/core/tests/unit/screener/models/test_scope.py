import dataclasses

import pytest

from equicast.screener._models import (
    Scope,
    ScopeRule,
)


def test_a_scope_covers_the_selected_rules_unless_everything_is_chosen() -> None:
    assert Scope() == Scope(everything=False, rules=(), limit=None)
    assert Scope(rules=(ScopeRule("region", ("us",)),)).rules[0].values == ("us",)


@pytest.mark.parametrize(
    "instance",
    [Scope(), ScopeRule("region", ("us",))],
)
def test_scope_and_its_rules_are_frozen(instance: object) -> None:
    field = dataclasses.fields(instance)[0].name  # type: ignore[arg-type]

    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(instance, field, "changed")

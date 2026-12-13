"""Profiles and GUIDs can be read without a session, and a user's GUID from their own."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from equicast import EquiCast
from equicast.models import UserProfile

if TYPE_CHECKING:
    from pathlib import Path

PASSWORD = "a long password"


@pytest.fixture
def ec(tmp_path: Path) -> EquiCast:
    return EquiCast(tmp_path / "equicast.db")


def test_no_accounts_means_no_profiles_or_guids(ec: EquiCast) -> None:
    assert ec.profiles() == []
    assert ec.guids() == []


def test_profiles_are_oldest_first_without_a_login(ec: EquiCast) -> None:
    ec.register("carol", PASSWORD)
    ec.register("alice", PASSWORD)
    assert ec.profiles() == [UserProfile("carol"), UserProfile("alice")]


def test_a_profile_carries_the_picture(ec: EquiCast) -> None:
    ec.register("alice", PASSWORD)
    session = ec.login("alice", PASSWORD)
    session.profile.update("alice", "Alice", "A", b"\x89PNG", "image/png")
    assert ec.profiles() == [UserProfile("alice", b"\x89PNG", "image/png")]


def test_the_session_guid_is_one_of_the_guids(ec: EquiCast) -> None:
    ec.register("alice", PASSWORD)
    ec.register("bob", PASSWORD)
    guid = ec.login("bob", PASSWORD).profile.guid()
    assert guid is not None
    assert ec.guids()[1] == guid
    assert len(set(ec.guids())) == 2


def test_the_guid_is_read_before_the_account_is_deleted(ec: EquiCast) -> None:
    ec.register("alice", PASSWORD)
    session = ec.login("alice", PASSWORD)
    guid = session.profile.guid()
    session.profile.delete(PASSWORD)
    assert guid is not None
    assert guid not in ec.guids()


def test_the_screener_scope_is_none_until_saved(ec: EquiCast) -> None:
    ec.register("alice", PASSWORD)
    session = ec.login("alice", PASSWORD)
    assert session.profile.screener_scope() is None


def test_a_saved_screener_scope_is_read_back_by_session_and_guid(ec: EquiCast) -> None:
    from equicast.models import Scope, ScopeRule

    ec.register("alice", PASSWORD)
    session = ec.login("alice", PASSWORD)
    scope = Scope(everything=False, rules=(ScopeRule("sector", ("Tech",)),), limit=50)
    session.profile.set_screener_scope(scope)
    guid = session.profile.guid()
    assert guid is not None
    assert session.profile.screener_scope() == scope
    assert ec.screener_scope(guid) == scope


def test_an_unknown_guid_has_no_screener_scope(ec: EquiCast) -> None:
    assert ec.screener_scope("no-such-guid") is None

"""The Server-Timing header of an import's preview and commit."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi.testclient import TestClient

CSV = "ticker,no_of_shares,average_price\nAAPL,2,100\nMSFT,1,50\n"


def test_preview_and_commit_say_where_their_time_went(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    account = client.post(
        "/api/v1/users/me/accounts", json={"name": "ISA", "account_type": "ISA"}
    ).json()["id"]
    preview = client.post(
        f"/api/v1/users/me/accounts/{account}/imports",
        json={"source": "average_price", "content": CSV},
    )
    assert [p.split(";")[0] for p in preview.headers["Server-Timing"].split(", ")] == [
        "read",
        "build",
    ]
    commit = client.post(f"/api/v1/users/me/imports/{preview.json()['import_id']}/commit", json={})
    phases = {p.split(";")[0] for p in commit.headers["Server-Timing"].split(", ")}
    assert phases == {"save", "names", "delisting"}

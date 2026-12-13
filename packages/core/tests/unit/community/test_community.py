from __future__ import annotations

import json
import logging
import threading
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError

import pytest

from equicast.community._community import CommunityList, _config_path

from .conftest import Reply, Server, write_json

URL = "https://lists.example/list.json"


class Words(CommunityList[list[str]]):
    """A list of non-empty strings under the key ``words``."""

    KEY = "words"

    def parse(self, raw: Any) -> list[str]:
        if not isinstance(raw, list):
            return []
        return [item for item in raw if isinstance(item, str) and item]


def make(tmp_path: Path, max_bytes: int = 1000, timeout: int = 7) -> Words:
    return Words(tmp_path / "cache" / "list.json", URL, tmp_path / "seed.json", max_bytes, timeout)


# --- config_path --------------------------------------------------------------------------------


def test_config_path_is_under_local_app_data(app_data: Path) -> None:
    assert _config_path("Config", "x.json") == (
        app_data / "ColdSoft Technologies" / "equiCast" / "Config" / "x.json"
    )


def test_config_path_falls_back_to_the_home_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    assert _config_path("Config", "x.json") == (
        tmp_path
        / "home"
        / ".local"
        / "share"
        / "ColdSoft Technologies"
        / "equiCast"
        / "Config"
        / "x.json"
    )


def test_config_path_does_not_create_anything(app_data: Path) -> None:
    _config_path("Config", "x.json")
    assert not app_data.exists()


# --- the base class -----------------------------------------------------------------------------


def test_the_base_class_cannot_parse() -> None:
    with pytest.raises(NotImplementedError):
        CommunityList(Path("a"), URL, Path("b"), 1, 1).parse([])


def test_the_base_key_is_empty() -> None:
    assert CommunityList.KEY == ""


# --- items --------------------------------------------------------------------------------------


def test_items_are_empty_without_any_file(tmp_path: Path) -> None:
    assert make(tmp_path).items() == []


def test_items_come_from_the_seed_before_a_fetch(tmp_path: Path) -> None:
    write_json(tmp_path / "seed.json", {"words": ["a", "b"]})
    assert make(tmp_path).items() == ["a", "b"]


def test_the_stored_list_wins_over_the_seed(tmp_path: Path) -> None:
    write_json(tmp_path / "seed.json", {"words": ["seed"]})
    write_json(tmp_path / "cache" / "list.json", {"words": ["stored"]})
    assert make(tmp_path).items() == ["stored"]


def test_a_broken_stored_file_falls_back_to_the_seed(tmp_path: Path) -> None:
    write_json(tmp_path / "seed.json", {"words": ["seed"]})
    (tmp_path / "cache").mkdir()
    (tmp_path / "cache" / "list.json").write_text("not json", encoding="utf-8")
    assert make(tmp_path).items() == ["seed"]


@pytest.mark.parametrize("content", ["[]", "null", '"text"', "5"])
def test_a_file_that_is_not_an_object_is_ignored(tmp_path: Path, content: str) -> None:
    (tmp_path / "seed.json").write_text(content, encoding="utf-8")
    assert make(tmp_path).items() == []


def test_a_file_without_the_key_gives_an_empty_list(tmp_path: Path) -> None:
    write_json(tmp_path / "seed.json", {"other": ["a"]})
    assert make(tmp_path).items() == []


def test_items_drop_what_the_parser_rejects(tmp_path: Path) -> None:
    write_json(tmp_path / "seed.json", {"words": ["a", 5, "", None, "b"]})
    assert make(tmp_path).items() == ["a", "b"]


def test_items_are_read_once(tmp_path: Path) -> None:
    seed = tmp_path / "seed.json"
    write_json(seed, {"words": ["first"]})
    community = make(tmp_path)
    first = community.items()
    write_json(seed, {"words": ["second"]})
    assert community.items() is first
    assert community.items() == ["first"]


def test_an_empty_list_is_kept_not_read_again(tmp_path: Path) -> None:
    seed = tmp_path / "seed.json"
    write_json(seed, {"words": []})
    community = make(tmp_path)
    assert community.items() == []
    write_json(seed, {"words": ["late"]})
    assert community.items() == []


def test_a_directory_in_place_of_the_file_is_ignored(tmp_path: Path) -> None:
    (tmp_path / "cache" / "list.json").mkdir(parents=True)
    assert make(tmp_path).items() == []


# --- refresh ------------------------------------------------------------------------------------


def test_refresh_stores_and_uses_the_new_list(tmp_path: Path, server: Server) -> None:
    server.serve({"version": 3, "words": ["new"]}, etag='"abc"')
    community = make(tmp_path)
    assert community.refresh() is True
    assert community.items() == ["new"]
    stored = json.loads((tmp_path / "cache" / "list.json").read_text("utf-8"))
    assert stored == {"etag": '"abc"', "version": 3, "words": ["new"]}


def test_a_new_instance_reads_what_was_stored(tmp_path: Path, server: Server) -> None:
    server.serve({"words": ["new"]})
    make(tmp_path).refresh()
    assert make(tmp_path).items() == ["new"]


def test_refresh_requests_the_url_with_the_timeout(tmp_path: Path, server: Server) -> None:
    server.serve({"words": []})
    make(tmp_path, timeout=7).refresh()
    [(request, timeout)] = server.requests
    assert request.full_url == URL
    assert timeout == 7


def test_refresh_asks_for_json_as_equicast(tmp_path: Path, server: Server) -> None:
    server.serve({"words": []})
    make(tmp_path).refresh()
    request = server.requests[0][0]
    assert request.get_header("Accept") == "application/json"
    assert request.get_header("User-agent") == "equiCast"
    assert request.get_header("If-none-match") is None


def test_refresh_sends_the_stored_etag(tmp_path: Path, server: Server) -> None:
    write_json(tmp_path / "cache" / "list.json", {"etag": '"abc"', "words": ["old"]})
    server.serve({"words": ["new"]}, etag='"def"')
    make(tmp_path).refresh()
    assert server.requests[0][0].get_header("If-none-match") == '"abc"'


def test_refresh_reads_at_most_one_byte_over_the_limit(tmp_path: Path, server: Server) -> None:
    server.serve({"words": ["a"]})
    make(tmp_path, max_bytes=500).refresh()
    assert server.reply is not None
    assert server.reply.read_sizes == [501]


def test_a_list_exactly_at_the_limit_is_accepted(tmp_path: Path, server: Server) -> None:
    server.serve({"words": ["a"]})
    assert server.reply is not None
    limit = len(server.reply.body)
    assert make(tmp_path, max_bytes=limit).refresh() is True


def test_a_list_over_the_limit_is_refused_and_logged(
    tmp_path: Path, server: Server, caplog: pytest.LogCaptureFixture
) -> None:
    server.serve({"words": ["a"]})
    assert server.reply is not None
    community = make(tmp_path, max_bytes=len(server.reply.body) - 1)
    with caplog.at_level(logging.WARNING, logger="equicast.core"):
        assert community.refresh() is False
    assert "too large" in caplog.text
    assert not (tmp_path / "cache" / "list.json").exists()


@pytest.mark.parametrize(
    "error",
    [
        HTTPError(URL, 304, "Not Modified", None, None),  # type: ignore[arg-type]
        HTTPError(URL, 404, "Not Found", None, None),  # type: ignore[arg-type]
        URLError("offline"),
        OSError("reset"),
        TimeoutError("slow"),
        ConnectionError("refused"),
    ],
)
def test_a_failed_fetch_keeps_what_was_stored(
    tmp_path: Path, server: Server, error: BaseException, caplog: pytest.LogCaptureFixture
) -> None:
    write_json(tmp_path / "cache" / "list.json", {"words": ["kept"]})
    server.error = error
    community = make(tmp_path)
    with caplog.at_level(logging.WARNING, logger="equicast.core"):
        assert community.refresh() is False
    assert "could not refresh the community list words" in caplog.text
    assert community.items() == ["kept"]
    assert json.loads((tmp_path / "cache" / "list.json").read_text("utf-8")) == {"words": ["kept"]}


def test_a_page_that_is_not_json_is_refused(tmp_path: Path, server: Server) -> None:
    server.reply = Reply(b"<html>not json</html>")
    assert make(tmp_path).refresh() is False


@pytest.mark.parametrize("payload", [[], "text", 5, None])
def test_a_page_that_is_not_an_object_stores_an_empty_list(
    tmp_path: Path, server: Server, payload: Any
) -> None:
    server.serve(payload)
    community = make(tmp_path)
    assert community.refresh() is True
    assert community.items() == []
    stored = json.loads((tmp_path / "cache" / "list.json").read_text("utf-8"))
    assert stored == {"etag": None, "version": None, "words": []}


def test_refresh_stores_only_the_well_formed_entries(tmp_path: Path, server: Server) -> None:
    server.serve({"words": ["a", 1, "", "b"]})
    community = make(tmp_path)
    community.refresh()
    assert community.items() == ["a", "b"]


def test_refresh_replaces_the_items_already_read(tmp_path: Path, server: Server) -> None:
    write_json(tmp_path / "seed.json", {"words": ["seed"]})
    community = make(tmp_path)
    assert community.items() == ["seed"]
    server.serve({"words": ["fresh"]})
    community.refresh()
    assert community.items() == ["fresh"]


def test_a_missing_etag_is_stored_as_none(tmp_path: Path, server: Server) -> None:
    server.serve({"words": []})
    make(tmp_path).refresh()
    assert json.loads((tmp_path / "cache" / "list.json").read_text("utf-8"))["etag"] is None


def test_refresh_creates_the_missing_folder_and_leaves_no_temp_file(
    tmp_path: Path, server: Server
) -> None:
    server.serve({"words": ["a"]})
    make(tmp_path).refresh()
    assert [p.name for p in (tmp_path / "cache").iterdir()] == ["list.json"]


def test_refresh_replaces_an_earlier_stored_file(tmp_path: Path, server: Server) -> None:
    write_json(tmp_path / "cache" / "list.json", {"etag": '"old"', "words": ["old"]})
    server.serve({"words": ["new"]}, etag='"new"')
    make(tmp_path).refresh()
    stored = json.loads((tmp_path / "cache" / "list.json").read_text("utf-8"))
    assert (stored["etag"], stored["words"]) == ('"new"', ["new"])


def test_an_unwritable_location_still_uses_the_list_in_memory(
    tmp_path: Path, server: Server, caplog: pytest.LogCaptureFixture
) -> None:
    blocker = tmp_path / "blocker"
    blocker.write_text("x", encoding="utf-8")
    community = Words(blocker / "list.json", URL, tmp_path / "seed.json", 1000, 7)
    server.serve({"words": ["a"]})
    with caplog.at_level(logging.WARNING, logger="equicast.core"):
        assert community.refresh() is True
    assert "could not save the community list" in caplog.text
    assert community.items() == ["a"]


def test_a_stored_file_that_is_not_an_object_sends_no_etag(tmp_path: Path, server: Server) -> None:
    (tmp_path / "cache").mkdir()
    (tmp_path / "cache" / "list.json").write_text("[1]", encoding="utf-8")
    server.serve({"words": []})
    make(tmp_path).refresh()
    assert server.requests[0][0].get_header("If-none-match") is None


# --- threads ------------------------------------------------------------------------------------


def test_threads_reading_and_refreshing_together_stay_consistent(
    tmp_path: Path, server: Server
) -> None:
    write_json(tmp_path / "seed.json", {"words": ["seed"]})
    server.serve({"words": ["fresh"]})
    community = make(tmp_path)
    seen: list[list[str]] = []
    errors: list[Exception] = []

    def work(refresh: bool) -> None:
        try:
            if refresh:
                community.refresh()
            seen.append(community.items())
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=work, args=(i % 3 == 0,)) for i in range(12)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert errors == []
    assert all(items in (["seed"], ["fresh"]) for items in seen)
    assert community.items() == ["fresh"]

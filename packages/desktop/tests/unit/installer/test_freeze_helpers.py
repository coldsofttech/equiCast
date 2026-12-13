from pathlib import Path

from _freeze_files import (
    _compile_sources,
    _package_data,
    _third_party_licences,
    _without_dist_info,
)
from _freeze_modules import _stdlib_modules


def test_stdlib_modules_include_lazy_imports_and_skip_node_modules(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text(
        "def run():\n    import csv\n    from json import decoder\n    import yfinance\n"
    )
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "other.py").write_text("import zipfile\n")

    assert _stdlib_modules([tmp_path]) == ["csv", "json", "json.decoder"]


def test_package_data_has_no_stubs() -> None:
    names = [Path(source).name for source, _ in _package_data(["equicast-desktop"])]

    assert not any(name.endswith((".pyi", ".pyc")) or name == "py.typed" for name in names)


def test_compile_sources_converts_only_the_listed_folders(tmp_path: Path) -> None:
    source = tmp_path / "a.py"
    source.write_text("X = 1\n")
    entries = [("lib/a.py", str(source), "DATA"), ("other/a.py", str(source), "DATA")]

    converted = _compile_sources(entries, ["lib"], tmp_path / "work")

    assert [entry[0] for entry in converted] == ["lib/a.pyc", "other/a.py"]
    assert Path(converted[0][1]).is_file()


def test_licences_are_collected_before_dist_info_is_dropped(tmp_path: Path) -> None:
    licence = tmp_path / "LICENSE"
    licence.write_text("Be nice.")
    entries = [("pkg-1.0.dist-info/LICENSE", str(licence), "DATA"), ("pkg/a", "a", "DATA")]

    _, written, _ = _third_party_licences(entries, tmp_path / "work")

    assert "Be nice." in Path(written).read_text(encoding="utf-8")
    assert _without_dist_info(entries) == [("pkg/a", "a", "DATA")]

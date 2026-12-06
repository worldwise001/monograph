"""Tests for the command line."""

import io
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from monograph import cli
from monograph.config import get_settings


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    monkeypatch.setenv("MONOGRAPH_DATA_DIR", str(tmp_path / "data"))
    get_settings.cache_clear()
    yield tmp_path / "data"
    get_settings.cache_clear()


def test_import(data_dir: Path, tmp_path: Path, pdfs: dict[str, Path]) -> None:
    folder = tmp_path / "in"
    (folder / "nested").mkdir(parents=True)
    (folder / "a.pdf").write_bytes(pdfs["a"].read_bytes())
    (folder / "nested" / "b.PDF").write_bytes(pdfs["b"].read_bytes())
    (folder / "notes.txt").write_text("ignored")
    (folder / "fake.pdf").write_text("not a pdf")
    out = io.StringIO()
    assert cli.main(["import", str(folder), str(pdfs["a"]), str(tmp_path / "missing.pdf")], out) == 1
    lines = out.getvalue().splitlines()
    assert lines[0].startswith("added    ") and lines[0].endswith("#1 Foundations of Widget Analysis for Practitioners")
    assert lines[1].startswith("failed   ") and "fake.pdf" in lines[1]
    assert lines[2].startswith("added    ") and "b.PDF" in lines[2]
    assert lines[3].startswith("existing ")
    assert lines[4].startswith("failed   ") and "missing.pdf" in lines[4]
    assert (data_dir / "monograph.db").is_file()
    assert len(list((data_dir / "pdfs").glob("*.pdf"))) == 2

    clean = io.StringIO()
    assert cli.main(["import", str(pdfs["c"])], clean) == 0


def test_serve(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[Any, ...]] = []
    import uvicorn

    monkeypatch.setattr(uvicorn, "run", lambda *args, **kwargs: calls.append((args, kwargs)))
    assert cli.main(["serve", "--port", "9000"]) == 0
    assert calls == [
        (("monograph.api:create_app",), {"factory": True, "host": "127.0.0.1", "port": 9000, "reload": False})
    ]


def test_requires_command() -> None:
    with pytest.raises(SystemExit):
        cli.main([])

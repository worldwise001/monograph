"""Tests for settings."""

from pathlib import Path

import pytest

from monograph.config import Settings


def test_defaults_and_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    assert Settings().crossref_members == [320, 263]
    monkeypatch.setenv("MONOGRAPH_DATA_DIR", "/srv/mono")
    monkeypatch.setenv("MONOGRAPH_CROSSREF_MEMBERS", "[1]")
    settings = Settings()
    assert settings.database_url == "sqlite:////srv/mono/monograph.db"
    assert settings.pdf_dir == Path("/srv/mono/pdfs")
    assert settings.crossref_members == [1]

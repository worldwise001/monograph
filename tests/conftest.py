"""Fixtures: a three-paper library drawn with reportlab, settings in a temp dir, and an in-memory database.

The papers have known relationships:

* B cites A by title, C cites A by the DOI printed on A's first page;
* A and B both cite the same two outside works (one by DOI, one by title);
* C cites nothing the others cite.
"""

from collections.abc import Iterator
from pathlib import Path

import pytest
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas
from sqlalchemy.orm import Session

from monograph.config import Settings
from monograph.models import make_sessionmaker

WIDTH, HEIGHT = letter
FILLER = (
    "Widgets are small devices whose behaviour is well understood in isolation but poorly understood in "
    "combination, which motivates the careful study presented in this paper. "
)
SURVEY = "Gadget Theory: A Survey of Methods and Open Problems"
SURVEY_REF = f"Ivy Researcher. 2015. {SURVEY}. ACM Computing Surveys 47, 3, 1-30."
MEASURE_REF = "Lee Measurer. 2018. Measuring widgets at scale. In Proceedings of WidgetConf. doi:10.5555/measure.2018"
TITLES = {
    "a": "Foundations of Widget Analysis for Practitioners",
    "b": "Advanced Widget Analysis Techniques in the Field",
    "c": "Notes on the Botany of Alpine Meadows",
}
REFERENCES = {
    "a": [MEASURE_REF, SURVEY_REF, "Kim Other. 2001. Unrelated early work on sprockets. Sprocket Journal 2, 1-9."],
    "b": [
        f"Ada Author and Bob Writer. 2020. {TITLES['a']}. In Proceedings of WidgetConf. 1-10.",
        MEASURE_REF,
        SURVEY_REF,
    ],
    "c": [
        "Ada Author. 2020. Widget foundations. WidgetConf. doi:10.5555/widget.found.2020",
        "Rosa Botanist. 1999. Alpine flora of the northern ranges. Botany Letters 12, 4-8.",
    ],
}


def _write(canvas: Canvas, text: str, y: float, font: str = "Times-Roman", size: float = 10) -> float:
    """Draw wrapped text from ``y`` downwards and return the next free y position."""
    canvas.setFont(font, size)
    for line in simpleSplit(text, font, size, WIDTH - 144):
        canvas.drawString(72, y, line)
        y -= size * 1.3
    return y


def build_paper(path: Path, key: str) -> Path:
    """Draw one of the fixture papers ("a", "b" or "c") as a one-page PDF and return its path."""
    canvas = Canvas(str(path), pagesize=letter)
    y = _write(canvas, TITLES[key], HEIGHT - 72, "Times-Bold", 18)
    y = _write(canvas, "Ada Author and Bob Writer", y - 8, size=12)
    if key == "a":
        y = _write(canvas, "DOI: 10.5555/widget.found.2020", y, size=9)
    y = _write(canvas, "Abstract", y - 12, "Times-Bold", 12)
    y = _write(canvas, FILLER * 2, y - 4)
    y = _write(canvas, "1 Introduction", y - 12, "Times-Bold", 12)
    citations = ", ".join(f"[{n}]" for n in range(1, len(REFERENCES[key]) + 1))
    y = _write(canvas, FILLER * 3 + f"We build on {citations}.", y - 4)
    y = _write(canvas, "References", y - 12, "Times-Bold", 12)
    for number, entry in enumerate(REFERENCES[key], start=1):
        y = _write(canvas, f"[{number}] {entry}", y - 2, size=8)
    canvas.save()
    return path


@pytest.fixture(scope="session")
def pdfs(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    """Paths to the three fixture PDFs, keyed "a", "b", "c"."""
    folder = tmp_path_factory.mktemp("pdfs")
    return {key: build_paper(folder / f"{key}.pdf", key) for key in TITLES}


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """Settings pointing at a fresh data directory and no frontend."""
    return Settings(data_dir=tmp_path / "data", frontend_dir=tmp_path / "no-frontend", contact_email="")


@pytest.fixture
def session() -> Iterator[Session]:
    """A session on a fresh in-memory database."""
    with make_sessionmaker("sqlite://")() as db:
        yield db

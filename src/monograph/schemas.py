"""Response bodies of the HTTP API. FastAPI turns these into the OpenAPI schema at ``/docs``."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ReferenceOut(BaseModel):
    """A bibliography entry of a paper.

    Attributes:
        position: Order in the bibliography, from 0.
        raw: The entry as printed.
        label: Its label ("12"), when numbered.
        title: Parsed title.
        authors: Parsed author names.
        venue: Parsed venue.
        year: Parsed year.
        doi: Parsed DOI.
        url: First non-DOI URL.
        cited: How often the paper's text cites this entry.
        matched_paper_id: The library paper this entry refers to, if any.
    """

    model_config = ConfigDict(from_attributes=True)

    position: int
    raw: str
    label: str | None
    title: str | None
    authors: list[str]
    venue: str | None
    year: int | None
    doi: str | None
    url: str | None
    cited: int
    matched_paper_id: int | None


class SectionOut(BaseModel):
    """A section of a paper.

    Attributes:
        heading: Heading text.
        number: Section number ("3.2"), if numbered.
        level: Nesting depth, 1 for top-level.
        paragraphs: Body paragraphs.
    """

    heading: str
    number: str | None
    level: int
    paragraphs: list[str]


class PaperSummary(BaseModel):
    """A library paper as shown in lists.

    Attributes:
        id: Library id.
        title: Parsed title.
        filename: Uploaded file name.
        authors: Parsed author names.
        doi: The paper's own DOI, when printed on its first page.
        pages: Page count.
        added_at: When it was added.
        reference_count: Number of parsed references.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str | None
    filename: str
    authors: list[str]
    doi: str | None
    pages: int
    added_at: datetime
    reference_count: int


class PaperDetail(PaperSummary):
    """A library paper with its full parsed content.

    Attributes:
        abstract: The abstract.
        keywords: Keywords and classification terms.
        sections: Body sections.
        references: Bibliography.
    """

    abstract: str | None
    keywords: list[str]
    sections: list[SectionOut]
    references: list[ReferenceOut]


class RelatedOut(BaseModel):
    """Another library paper and how it relates.

    Attributes:
        paper: The other paper.
        shared: Outside works both papers cite.
        cites: Whether the paper in question cites it.
        cited_by: Whether it cites the paper in question.
        score: Ranking score.
    """

    paper: PaperSummary
    shared: int
    cites: bool
    cited_by: bool
    score: int


class NodeOut(BaseModel):
    """A graph node.

    Attributes:
        id: ``paper:<id>`` or ``work:<key>``.
        kind: ``paper`` or ``work``.
        label: Display title.
        paper_id: Library id, for papers.
        citations: Number of citing library papers.
    """

    model_config = ConfigDict(from_attributes=True)

    id: str
    kind: str
    label: str
    paper_id: int | None
    citations: int


class EdgeOut(BaseModel):
    """A citation edge.

    Attributes:
        source: Citing node id.
        target: Cited node id.
        weight: In-text citation count.
    """

    model_config = ConfigDict(from_attributes=True)

    source: str
    target: str
    weight: int


class GraphOut(BaseModel):
    """The library's citation graph.

    Attributes:
        nodes: Papers and shared outside works.
        edges: Citations.
    """

    model_config = ConfigDict(from_attributes=True)

    nodes: list[NodeOut]
    edges: list[EdgeOut]

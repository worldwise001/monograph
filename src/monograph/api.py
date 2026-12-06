"""The HTTP API and, when built, the web frontend. Interactive API docs are served at ``/docs``."""

from collections.abc import Iterator
from pathlib import Path
from typing import Annotated, Any

import httpx
from fastapi import APIRouter, Depends, FastAPI, File, HTTPException, Query, Request, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from monograph import crossref, graph, library
from monograph.config import Settings, get_settings
from monograph.models import Paper, make_sessionmaker
from monograph.schemas import GraphOut, PaperDetail, PaperSummary, RelatedOut

router = APIRouter(prefix="/api")


def get_session(request: Request) -> Iterator[Session]:
    """Yield a database session for one request.

    Args:
        request: The current request; its app holds the session factory.

    Yields:
        A session, closed after the request.
    """
    with request.app.state.sessionmaker() as session:
        yield session


def get_crossref(request: Request) -> httpx.Client:
    """Return the shared CrossRef HTTP client.

    Args:
        request: The current request; its app holds the client.

    Returns:
        The client.
    """
    client: httpx.Client = request.app.state.crossref
    return client


def get_app_settings(request: Request) -> Settings:
    """Return the settings the app was created with.

    Args:
        request: The current request.

    Returns:
        The settings.
    """
    settings: Settings = request.app.state.settings
    return settings


SessionDep = Annotated[Session, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_app_settings)]


def summary(paper: Paper) -> PaperSummary:
    """Convert a paper to its list representation.

    Args:
        paper: A library paper.

    Returns:
        The summary.
    """
    return PaperSummary.model_validate({**_columns(paper), "reference_count": len(paper.references)})


def detail(paper: Paper) -> PaperDetail:
    """Convert a paper to its full representation.

    Args:
        paper: A library paper.

    Returns:
        The detail, including sections and references.
    """
    return PaperDetail.model_validate(
        {**_columns(paper), "reference_count": len(paper.references), "references": paper.references}
    )


def _columns(paper: Paper) -> dict[str, Any]:
    """Return a paper's column values as a dict.

    Args:
        paper: A library paper.

    Returns:
        Column name to value.
    """
    return {column.key: getattr(paper, column.key) for column in Paper.__table__.columns}


def _get_paper(session: Session, paper_id: int) -> Paper:
    """Load a paper or answer 404.

    Args:
        session: An open session.
        paper_id: The paper id.

    Returns:
        The paper.

    Raises:
        HTTPException: 404 when there is no such paper.
    """
    paper = session.get(Paper, paper_id)
    if paper is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"no paper {paper_id}")
    return paper


@router.get("/papers")
def list_papers(session: SessionDep) -> list[PaperSummary]:
    """List the library, newest first.

    Args:
        session: Database session.

    Returns:
        Summaries of every paper.
    """
    return [summary(paper) for paper in library.list_papers(session)]


@router.post("/papers", status_code=status.HTTP_201_CREATED)
def upload_paper(
    session: SessionDep, settings: SettingsDep, response: Response, file: Annotated[UploadFile, File()]
) -> PaperDetail:
    """Add a PDF to the library. Uploading a PDF that is already there returns it with status 200.

    Args:
        session: Database session.
        settings: App settings (for the PDF directory).
        response: Used to switch the status to 200 for duplicates.
        file: The uploaded PDF.

    Returns:
        The parsed paper.

    Raises:
        HTTPException: 415 when the upload is not a PDF.
    """
    try:
        paper, created = library.add_pdf(session, settings.pdf_dir, file.file.read(), file.filename or "upload.pdf")
    except library.NotAPdfError as error:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, str(error)) from error
    if not created:
        response.status_code = status.HTTP_200_OK
    return detail(paper)


@router.get("/papers/{paper_id}")
def get_paper(paper_id: int, session: SessionDep) -> PaperDetail:
    """Return one paper with its sections and references.

    Args:
        paper_id: The paper id.
        session: Database session.

    Returns:
        The paper.
    """
    return detail(_get_paper(session, paper_id))


@router.delete("/papers/{paper_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_paper(paper_id: int, session: SessionDep, settings: SettingsDep) -> None:
    """Remove a paper from the library.

    Args:
        paper_id: The paper id.
        session: Database session.
        settings: App settings (for the PDF directory).

    Raises:
        HTTPException: 404 when there is no such paper.
    """
    if not library.delete_paper(session, settings.pdf_dir, paper_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"no paper {paper_id}")


@router.get("/papers/{paper_id}/pdf")
def get_pdf(paper_id: int, session: SessionDep, settings: SettingsDep) -> FileResponse:
    """Return the stored PDF.

    Args:
        paper_id: The paper id.
        session: Database session.
        settings: App settings (for the PDF directory).

    Returns:
        The PDF file.
    """
    paper = _get_paper(session, paper_id)
    return FileResponse(settings.pdf_dir / f"{paper.sha256}.pdf", media_type="application/pdf", filename=paper.filename)


@router.get("/papers/{paper_id}/related")
def get_related(paper_id: int, session: SessionDep) -> list[RelatedOut]:
    """Rank other library papers by shared references and direct citations.

    Args:
        paper_id: The paper id.
        session: Database session.

    Returns:
        Related papers, best first.
    """
    _get_paper(session, paper_id)
    return [
        RelatedOut(
            paper=summary(item.paper), shared=item.shared, cites=item.cites, cited_by=item.cited_by, score=item.score
        )
        for item in graph.related_papers(session, paper_id)
    ]


@router.get("/graph")
def get_graph(session: SessionDep, min_shared: Annotated[int, Query(ge=1)] = 2) -> GraphOut:
    """Return the citation graph of the library.

    Args:
        session: Database session.
        min_shared: Outside works appear when at least this many library papers cite them.

    Returns:
        Nodes and edges.
    """
    return GraphOut.model_validate(graph.build_graph(session, min_shared))


@router.get("/search")
def search_crossref(
    settings: SettingsDep,
    client: Annotated[httpx.Client, Depends(get_crossref)],
    q: Annotated[str, Query(min_length=1)],
    sort: str = "relevance",
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> crossref.SearchResult:
    """Search CrossRef for works from the configured publishers.

    Args:
        settings: App settings (members, contact email).
        client: CrossRef HTTP client.
        q: Search text.
        sort: ``relevance``, ``published`` or ``citations``.
        limit: Maximum results.

    Returns:
        Matching works.

    Raises:
        HTTPException: 422 for an unknown sort, 502 when CrossRef fails.
    """
    try:
        return crossref.search(client, q, settings.crossref_members, sort, limit, settings.contact_email)
    except ValueError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
    except httpx.HTTPError as error:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"CrossRef request failed: {error}") from error


def mount_frontend(app: FastAPI, frontend_dir: Path) -> None:
    """Serve the built single-page frontend, falling back to ``index.html`` for client-side routes.

    Args:
        app: The application.
        frontend_dir: Directory containing ``index.html`` and assets.
    """
    root = frontend_dir.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str) -> FileResponse:
        """Return a frontend asset, or the app shell for any other path.

        Args:
            path: Requested path.

        Returns:
            The file.

        Raises:
            HTTPException: 404 for unknown ``api/`` paths.
        """
        if path.startswith("api/"):
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        candidate = (root / path).resolve()
        if candidate.is_file() and candidate.is_relative_to(root):
            return FileResponse(candidate)
        return FileResponse(root / "index.html")


def create_app(settings: Settings | None = None, crossref_client: httpx.Client | None = None) -> FastAPI:
    """Create the monograph application.

    Args:
        settings: Configuration; defaults to the environment's.
        crossref_client: HTTP client for CrossRef; defaults to one for ``settings.crossref_url``.

    Returns:
        The FastAPI app.
    """
    settings = settings or get_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    app = FastAPI(title="monograph", version="0.2.0", description=__doc__)
    app.state.settings = settings
    app.state.sessionmaker = make_sessionmaker(settings.database_url)
    app.state.crossref = crossref_client or httpx.Client(
        base_url=settings.crossref_url,
        timeout=20,
        headers={"User-Agent": "monograph/0.2 (+https://github.com/worldwise001/monograph)"},
    )
    app.include_router(router)
    if (settings.frontend_dir / "index.html").is_file():
        mount_frontend(app, settings.frontend_dir)
    return app

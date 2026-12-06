"""Command line: ``monograph serve`` runs the web app, ``monograph import`` adds PDFs from disk."""

import argparse
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import TextIO

from monograph.config import get_settings
from monograph.library import NotAPdfError, add_pdf
from monograph.models import make_sessionmaker


def build_parser() -> argparse.ArgumentParser:
    """Return the argument parser for the ``monograph`` command.

    Returns:
        The configured parser.
    """
    parser = argparse.ArgumentParser(prog="monograph", description="Relate research papers through their references.")
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="run the web app and API")
    serve.add_argument("--host", default="127.0.0.1", help="interface to bind (default: 127.0.0.1)")
    serve.add_argument("--port", type=int, default=8000, help="port (default: 8000)")
    serve.add_argument("--reload", action="store_true", help="restart on code changes (development)")
    importer = commands.add_parser("import", help="add PDFs (files or folders, searched recursively)")
    importer.add_argument("paths", nargs="+", type=Path, help="PDF files or directories")
    return parser


def iter_pdfs(paths: list[Path]) -> Iterator[Path]:
    """Expand files and directories into PDF paths.

    Args:
        paths: Files and directories given on the command line.

    Yields:
        Each PDF file, directories searched recursively in sorted order.
    """
    for path in paths:
        if path.is_dir():
            yield from sorted(p for p in path.rglob("*") if p.suffix.lower() == ".pdf" and p.is_file())
        else:
            yield path


def import_pdfs(paths: list[Path], out: TextIO) -> int:
    """Add PDFs to the library, reporting one line per file.

    Args:
        paths: Files and directories to import.
        out: Where progress goes.

    Returns:
        Number of files that failed.
    """
    settings = get_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    sessions = make_sessionmaker(settings.database_url)
    failures = 0
    for pdf in iter_pdfs(paths):
        try:
            with sessions() as session:
                paper, created = add_pdf(session, settings.pdf_dir, pdf.read_bytes(), pdf.name)
        except (OSError, NotAPdfError) as error:
            failures += 1
            print(f"failed   {pdf}: {error}", file=out, flush=True)
            continue
        state = "added   " if created else "existing"
        print(f"{state} {pdf} -> #{paper.id} {paper.title or '(untitled)'}", file=out, flush=True)
    return failures


def main(argv: list[str] | None = None, out: TextIO = sys.stdout) -> int:
    """Run the command line interface.

    Args:
        argv: Arguments without the program name; ``None`` reads ``sys.argv``.
        out: Where ``import`` reports progress.

    Returns:
        The process exit status: 0 on success, 1 when any import failed.
    """
    args = build_parser().parse_args(argv)
    if args.command == "import":
        return 1 if import_pdfs(args.paths, out) else 0
    import uvicorn

    uvicorn.run("monograph.api:create_app", factory=True, host=args.host, port=args.port, reload=args.reload)
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())

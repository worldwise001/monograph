"""Database tables: papers in the library and the references each one cites.

A reference is linked to another library paper (``matched_paper_id``) when monograph recognises it as the
same work. ``match_key`` identifies the cited work across papers (its DOI, or its normalised title), so
references that different papers share can be grouped even when the cited work is not in the library.
"""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker


class Base(DeclarativeBase):
    """Declarative base for monograph's tables."""


def _now() -> datetime:
    """Return the current UTC time.

    Returns:
        A timezone-aware timestamp.
    """
    return datetime.now(timezone.utc)


class Paper(Base):
    """A paper whose PDF was added to the library."""

    __tablename__ = "papers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sha256: Mapped[str] = mapped_column(String(64), unique=True)
    filename: Mapped[str] = mapped_column(String(512))
    title: Mapped[str | None] = mapped_column(Text)
    title_key: Mapped[str | None] = mapped_column(Text, index=True)
    authors: Mapped[list[str]] = mapped_column(JSON, default=list)
    abstract: Mapped[str | None] = mapped_column(Text)
    keywords: Mapped[list[str]] = mapped_column(JSON, default=list)
    year: Mapped[int | None] = mapped_column(Integer)
    doi: Mapped[str | None] = mapped_column(String(256), index=True)
    pages: Mapped[int] = mapped_column(Integer, default=0)
    sections: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    added_at: Mapped[datetime] = mapped_column(default=_now)

    references: Mapped[list["Reference"]] = relationship(
        back_populates="paper",
        cascade="all, delete-orphan",
        order_by="Reference.position",
        foreign_keys="Reference.paper_id",
    )


class Reference(Base):
    """One bibliography entry of a library paper."""

    __tablename__ = "references"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    paper_id: Mapped[int] = mapped_column(ForeignKey("papers.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    raw: Mapped[str] = mapped_column(Text)
    label: Mapped[str | None] = mapped_column(String(32))
    title: Mapped[str | None] = mapped_column(Text)
    authors: Mapped[list[str]] = mapped_column(JSON, default=list)
    venue: Mapped[str | None] = mapped_column(Text)
    year: Mapped[int | None] = mapped_column(Integer)
    doi: Mapped[str | None] = mapped_column(String(256))
    url: Mapped[str | None] = mapped_column(Text)
    cited: Mapped[int] = mapped_column(Integer, default=0)
    match_key: Mapped[str | None] = mapped_column(Text, index=True)
    matched_paper_id: Mapped[int | None] = mapped_column(
        ForeignKey("papers.id", ondelete="SET NULL"), index=True, default=None
    )

    paper: Mapped[Paper] = relationship(back_populates="references", foreign_keys=[paper_id])


def make_sessionmaker(database_url: str) -> sessionmaker[Any]:
    """Create the tables if needed and return a session factory for the database.

    Args:
        database_url: SQLAlchemy database URL.

    Returns:
        A session factory bound to a new engine.
    """
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    _enable_sqlite_foreign_keys(engine)
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)


def _enable_sqlite_foreign_keys(engine: Engine) -> None:
    """Turn on SQLite foreign-key enforcement so cascades and SET NULL apply.

    Args:
        engine: The engine whose connections get the pragma.
    """
    from sqlalchemy import event

    @event.listens_for(engine, "connect")
    def _pragma(dbapi_connection: Any, _record: Any) -> None:
        """Run ``PRAGMA foreign_keys=ON`` on each new connection.

        Args:
            dbapi_connection: The raw DB-API connection.
            _record: Pool bookkeeping, unused.
        """
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

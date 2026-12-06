"""Runtime settings, read from ``MONOGRAPH_*`` environment variables (or a ``.env`` file)."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration for a monograph instance.

    Attributes:
        data_dir: Where the SQLite database and uploaded PDFs live.
        contact_email: Sent to CrossRef so requests use its "polite" pool; leave empty to stay anonymous.
        crossref_members: CrossRef member ids that searches are limited to (default: ACM and IEEE).
        crossref_url: Base URL of the CrossRef REST API.
        frontend_dir: Built web frontend to serve at ``/``; ignored when it does not exist.
    """

    model_config = SettingsConfigDict(env_prefix="MONOGRAPH_", env_file=".env", extra="ignore")

    data_dir: Path = Path("data")
    contact_email: str = ""
    crossref_members: list[int] = [320, 263]
    crossref_url: str = "https://api.crossref.org"
    frontend_dir: Path = Path("web/dist")

    @property
    def database_url(self) -> str:
        """SQLAlchemy URL of the SQLite database inside ``data_dir``.

        Returns:
            The database URL.
        """
        return f"sqlite:///{self.data_dir / 'monograph.db'}"

    @property
    def pdf_dir(self) -> Path:
        """Directory holding uploaded PDFs, named by their SHA-256.

        Returns:
            The PDF directory.
        """
        return self.data_dir / "pdfs"


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings, read once from the environment.

    Returns:
        The settings.
    """
    return Settings()

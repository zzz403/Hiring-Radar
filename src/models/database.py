import os
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

Base = declarative_base()

_engine = None
_SessionLocal = None


def get_database_url() -> str:
    url = os.getenv("DATABASE_URL", "sqlite:///data/jobs.db")
    if url.startswith("sqlite:///") and not url.startswith("sqlite:////"):
        db_path = url.replace("sqlite:///", "")
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return url


def init_db(database_url: str | None = None) -> None:
    global _engine, _SessionLocal

    url = database_url or get_database_url()
    _engine = create_engine(url, echo=False)
    _SessionLocal = sessionmaker(bind=_engine)

    Base.metadata.create_all(_engine)


@contextmanager
def get_session() -> Session:
    if _SessionLocal is None:
        init_db()

    session = _SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

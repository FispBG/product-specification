import os
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.services.errors import DomainError


default_file = Path(__file__).resolve().parents[2] / "data" / "lab.sqlite3"
engine = create_engine(os.environ.get("DATABASE_URL") or URL.create("sqlite", database=str(default_file)))


if engine.dialect.name == "sqlite":
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")


def get_session():
    with Session(engine, expire_on_commit=False) as session:
        yield session


@contextmanager
def atomic(session: Session):
    try:
        if session.get_bind().dialect.name == "sqlite":
            session.execute(text("BEGIN IMMEDIATE"))
        yield
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise DomainError("Запись конфликтует с уже сохранёнными данными.", 409) from exc
    except Exception:
        session.rollback()
        raise


def init_db():
    from backend.models.base import Base
    from backend.database.seed import seed

    if engine.dialect.name == "sqlite" and engine.url.database not in (None, "", ":memory:"):
        Path(engine.url.database).parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)
    with Session(engine) as session, atomic(session):
        seed(session)

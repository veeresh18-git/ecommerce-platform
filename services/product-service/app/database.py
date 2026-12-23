from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

# pool_pre_ping replaces connections that died, for example after a database restart.
engine = create_engine(settings.database_url.get_secret_value(), pool_pre_ping=True)
SessionLocal = sessionmaker(engine)


class Base(DeclarativeBase):
    pass


def get_session() -> Iterator[Session]:
    """Give each request its own session. Work that is not committed is rolled back."""
    with SessionLocal() as session:
        yield session


DbSession = Annotated[Session, Depends(get_session)]

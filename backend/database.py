import os

from sqlalchemy import create_engine

engine = create_engine(os.environ["DATABASE_URL"].replace("postgresql://", "postgresql+psycopg://", 1),
                       pool_pre_ping=True, hide_parameters=True,
                       connect_args={"options": "-c timezone=UTC"})


def connection():
    with engine.begin() as db:
        yield db

"""Shared fixtures. Every table belongs to a private, rolled-back schema."""
from uuid import uuid4

import pytest



@pytest.fixture(scope="session")
def seeded():
    from sqlalchemy import text
    from database import engine
    from seed import seed

    with engine.connect() as db:
        schema = "test_" + uuid4().hex
        db.execute(text("CREATE SCHEMA " + schema))
        db.execute(text("SET LOCAL search_path TO " + schema))
        seed(db)
        seed(db)
        yield db
        db.rollback()


@pytest.fixture
def db(seeded):
    transaction = seeded.begin_nested()
    try:
        yield seeded
    finally:
        transaction.rollback()


@pytest.fixture
def acme(db):
    from sqlalchemy import text

    return db.execute(text("SELECT id FROM organizations WHERE name='Acme Corporation'")).scalar_one()


@pytest.fixture
def owner(db):
    from sqlalchemy import text

    def lookup(alias):
        return db.execute(text("SELECT id FROM users WHERE email=:email"),
                          {"email": alias + ".test"}).scalar_one()
    return lookup

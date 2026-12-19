from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from auth import authenticate, resolve, revoke
from domain import START
from store import Conflict, own, report, save


def test_seed(db, acme):
    beta = db.execute(text("SELECT id FROM organizations WHERE name='Beta Corporation'")).scalar_one()
    assert report(db, acme, None)["summary"] == dict(eligible=23, respondents=10, participation=43.5, average=68)
    assert report(db, acme, "Engineering")["summary"] == dict(average=70, eligible=10, respondents=7, participation=70)
    assert report(db, acme, "Marketing")["summary"] == dict(eligible=8, respondents=3, participation=37.5)
    assert report(db, acme, "Empty Team")["summary"] == dict(eligible=0, respondents=0, participation=None)
    assert report(db, acme, "Operations")["summary"] == dict(eligible=5, respondents=0, participation=0)
    assert report(db, beta, "Product")["summary"] == dict(average=53.3, eligible=10, respondents=5, participation=50)
    # Average the six individual scores, including the respondent from Support.
    assert report(db, beta, None)["summary"] == dict(average=52.2, eligible=18, respondents=6, participation=33.3)
    assert report(db, beta, "Support")["summary"]["respondents"] == 1
    with pytest.raises(ValueError):
        report(db, acme, "Product")


def test_save_and_isolation(db, owner):
    employee, key = owner("alex@acme"), uuid4()
    save(db, employee, key, [None]*3, False)
    save(db, employee, key, [None, 1, 0], False)
    assert own(db, employee)["draft"]["answers"] == [None, 1, 0]
    with pytest.raises(Conflict):
        save(db, employee, uuid4(), [1, 2, 3], False)
    for other in ("product6@beta", "engineering8@acme"):
        assert own(db, owner(other))["draft"] is None
        with pytest.raises(Conflict):
            save(db, owner(other), key, [2, 3, 5], True)
    result = save(db, employee, key, [7, 8, 6], True)
    assert result["latest"]["score"] == 70
    assert result["draft"] is None
    for submit in (True, False):
        with pytest.raises(Conflict):
            save(db, employee, key, [1, 1, 1], submit)
    assert own(db, employee)["latest"]["score"] == 70
    assert save(db, employee, uuid4(), [10]*3, True)["latest"]["score"] == 100
    assert db.execute(text("SELECT count(*) FROM checkins WHERE employee_id=:id"),
                      {"id": employee}).scalar_one() == 2


def test_database_guards(db, owner):
    employee = owner("alex@acme")
    save(db, employee, uuid4(), [1, 2, 3], True)
    for query in [
        "UPDATE checkins SET question_1=2 WHERE employee_id=:id",
        "INSERT INTO checkins(employee_id,question_1,status) VALUES (:id,11,'DRAFT')",
        "INSERT INTO checkins(employee_id,status) VALUES (:id,'SUBMITTED')",
        "UPDATE users SET team_id=(SELECT id FROM teams WHERE name='Product') WHERE id=:id",
    ]:
        with pytest.raises(DBAPIError), db.begin_nested():
            db.execute(text(query), {"id": employee})


def test_threshold_and_start_boundary(db, acme, owner):
    for i in (4, 5):
        db.execute(text("""
            INSERT INTO checkins(employee_id, question_1, question_2, question_3, score, status, submitted_at)
            VALUES (:owner,0,0,0,0,'SUBMITTED',:start)
        """), {"owner": owner(f"marketing{i}@acme"), "start": START})
        summary = report(db, acme, "Marketing")["summary"]
        assert summary["respondents"] == i
        assert ("average" in summary) == (i == 5)


def test_sessions(db):
    email = "hr@beta.test"
    assert authenticate(db, email, "wrong") is None
    token = authenticate(db, email, "DemoOnly!26")
    user = resolve(db, token)
    assert (user["role"], user["org"]) == ("hr", "Beta Corporation")
    assert resolve(db, "invalid") is None
    revoke(db, token)
    assert resolve(db, token) is None
    token = authenticate(db, "alex@acme.test", "DemoOnly!26")
    assert resolve(db, token)["role"] == "employee"
    db.execute(text("UPDATE sessions SET expires=now()-interval '1 second'"))
    assert resolve(db, token) is None


def test_organization_threshold_and_timestamp_tie(db):
    org = db.execute(text("INSERT INTO organizations(name) VALUES ('Test') RETURNING id")).scalar_one()
    team = db.execute(text("""
        INSERT INTO teams(organization_id,name) VALUES (:org,'Test') RETURNING id
    """), {"org": org}).scalar_one()
    for i in range(1, 6):
        employee = db.execute(text("""
            INSERT INTO users(email,name,password_hash,role,organization_id,team_id)
            VALUES (:email,'Test','disabled','EMPLOYEE',:org,:team) RETURNING id
        """), {"org": org, "team": team, "email": f"test{i}@example.test"}).scalar_one()
        for value in [0, 10]:
            db.execute(text("""
                INSERT INTO checkins(id,employee_id,question_1,question_2,question_3,
                                     score,status,submitted_at)
                VALUES (:key,:owner,:v,:v,:v,:score,'SUBMITTED',:date)
            """), {"key": UUID(int=i * 100 + value), "owner": employee, "date": START,
                   "v": value, "score": value * 10})
        summary = report(db, org, None)["summary"]
        assert summary["respondents"] == i
        if i < 5:
            assert "average" not in summary
        else:
            assert summary["average"] == 100

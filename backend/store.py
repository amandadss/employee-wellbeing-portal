from sqlalchemy import text

from domain import START, END, dashboard, score, validate


def report(db, org_id, team):
    names = db.execute(text("""
        SELECT name FROM teams WHERE organization_id=:org ORDER BY name
    """), {"org": org_id}).scalars().all()
    if team is not None and team not in names:
        raise ValueError("Unknown team.")
    # Filter by month before LIMIT. Keep non-respondents in the denominator.
    rows = db.execute(text("""
        SELECT t.name AS team, (
            SELECT c.score FROM checkins c
            WHERE c.employee_id=u.id AND c.status='SUBMITTED'
              AND c.submitted_at >= :start AND c.submitted_at < :end
            ORDER BY c.submitted_at DESC, c.id DESC LIMIT 1
        ) AS score
        FROM users u JOIN teams t ON t.id=u.team_id AND t.organization_id=u.organization_id
        WHERE u.organization_id=:org AND u.role='EMPLOYEE'
          AND (CAST(:team AS text) IS NULL OR t.name=:team)
    """), {"start": START, "end": END, "org": org_id, "team": team}).mappings()
    return dashboard(names, rows, team)


def own(db, owner):
    rows = db.execute(text("""
        SELECT id, ARRAY[question_1,question_2,question_3] AS answers, score, submitted_at
        FROM checkins WHERE employee_id=:owner
        ORDER BY submitted_at DESC NULLS FIRST, id DESC LIMIT 2
    """), {"owner": owner}).mappings().all()
    return {"draft": next((r for r in rows if not r["submitted_at"]), None),
            "latest": next((r for r in rows if r["submitted_at"]), None)}


class Conflict(Exception):
    pass


def save(db, owner, key, answers, submit):
    validate(answers, submit)
    # Serialize competing tabs for this employee until the transaction ends.
    db.execute(text("SELECT id FROM users WHERE id=:owner FOR UPDATE"), {"owner": owner})
    previous = db.execute(text("""
        SELECT id FROM checkins WHERE employee_id=:owner AND status='DRAFT'
    """), {"owner": owner}).scalar()
    if previous and previous != key:
        raise Conflict
    value = score(answers) if submit else None
    saved = db.execute(text("""
        INSERT INTO checkins(id, employee_id, question_1, question_2, question_3,
                             score, status, submitted_at)
        VALUES (:id,:owner,:a,:b,:c,:score,:status, CASE WHEN :submit THEN clock_timestamp() END)
        ON CONFLICT (id) DO UPDATE SET question_1=excluded.question_1,
            question_2=excluded.question_2, question_3=excluded.question_3,
            score=excluded.score, status=excluded.status, updated_at=clock_timestamp(),
            submitted_at=excluded.submitted_at
        WHERE checkins.employee_id=excluded.employee_id AND checkins.status='DRAFT'
        RETURNING id
    """), {"id": key, "owner": owner, "a": answers[0], "b": answers[1], "c": answers[2],
           "score": value, "status": "SUBMITTED" if submit else "DRAFT", "submit": submit}).scalar()
    if not saved:
        raise Conflict
    return own(db, owner)

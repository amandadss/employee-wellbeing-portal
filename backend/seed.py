from datetime import timedelta
from pathlib import Path

from sqlalchemy import text

from database import engine
from domain import START, END, password_hash, score

ORGANIZATIONS = [
    ("Acme Corporation", "acme", 7, [("Engineering", 10, 7), ("Marketing", 8, 3),
                                     ("Operations", 5, 0), ("Empty Team", 0, 0)]),
    ("Beta Corporation", "beta", 3, [("Product", 10, 5), ("Support", 8, 1)]),
]


def seed(db):
    db.exec_driver_sql(Path(__file__).with_name("schema.sql").read_text())
    if db.execute(text("SELECT 1 FROM organizations LIMIT 1")).first():
        return

    def account(alias, name, team=None):
        return db.execute(text("""
            INSERT INTO users(email,name,password_hash,role,organization_id,team_id,created_at)
            VALUES (:email,:name,:password,:role,:org,:team,:date) RETURNING id
        """), {"email": f"{alias}@{domain}.test", "name": name,
               "password": password_hash("DemoOnly!26"), "role": "EMPLOYEE" if team else "HR",
               "org": org_id, "team": team, "date": START - timedelta(days=30)}).scalar_one()

    def entry(owner, answers, date=None):
        db.execute(text("""
            INSERT INTO checkins(employee_id,question_1,question_2,question_3,score,status,
                                 created_at,updated_at,submitted_at)
            VALUES (:owner,:a,:b,:c,:score,:status,:created,:created,:submitted)
        """), {"owner": owner, "a": answers[0], "b": answers[1], "c": answers[2],
               "score": score(answers) if date else None, "status": "SUBMITTED" if date else "DRAFT",
               "created": date or END + timedelta(days=1), "submitted": date})

    for org, domain, base, teams in ORGANIZATIONS:
        org_id = db.execute(text("INSERT INTO organizations(name) VALUES (:name) RETURNING id"),
                            {"name": org}).scalar_one()
        account("hr", "Sarah Smith" if domain == "acme" else "Lee Park")
        for team, size, responses in teams:
            team_id = db.execute(text("""
                INSERT INTO teams(organization_id,name) VALUES (:org,:team) RETURNING id
            """), {"org": org_id, "team": team}).scalar_one()
            for i in range(size):
                alias = team.lower() + str(i + 1)
                if team == "Operations" and i < 2:
                    alias = ["alex", "sam"][i]
                owner = account(alias, alias.capitalize(), team_id)
                if i < responses:
                    if i == 0:
                        entry(owner, [0, 0, 0], START)
                        entry(owner, [10, 10, 10], END)
                    entry(owner, [base, i + 3, 8], START + timedelta(days=i + 1))
                if i == size - 1 or alias == "sam" or (i == 0 and responses):
                    entry(owner, [base, None, 4])
                if alias == "sam":
                    entry(owner, [2, 3, 5], START - timedelta(seconds=1))


if __name__ == "__main__":
    with engine.begin() as db:
        seed(db)

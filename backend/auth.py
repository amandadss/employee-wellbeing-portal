from hashlib import sha256
from secrets import token_urlsafe

from sqlalchemy import text

from domain import matches


def digest(token):
    return sha256(token.encode()).hexdigest()


def resolve(db, token):
    return db.execute(text("""
        SELECT u.id, lower(u.role) AS role, u.name, u.organization_id, o.name AS org
        FROM users u JOIN sessions s ON u.id=s.owner
        JOIN organizations o ON o.id=u.organization_id
        WHERE s.digest=:digest AND s.expires>now()
    """), {"digest": digest(token)}).mappings().first()


def authenticate(db, email, password):
    user = db.execute(text("SELECT id,password_hash FROM users WHERE email=:email"),
                      {"email": email.strip().lower()}).mappings().first()
    if not user or not matches(password, user["password_hash"]):
        return None
    token = token_urlsafe(32)
    db.execute(text("DELETE FROM sessions WHERE expires<=now()"))
    db.execute(text("INSERT INTO sessions VALUES (:key,:owner,now()+interval '8 hours')"),
               {"key": digest(token), "owner": user["id"]})
    return token


def revoke(db, token):
    db.execute(text("DELETE FROM sessions WHERE digest=:key"), {"key": digest(token)})

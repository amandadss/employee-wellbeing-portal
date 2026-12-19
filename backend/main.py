from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text

from database import connection
from schemas import Login, Profile, Entry, History, Report

from domain import require_role
from auth import authenticate, resolve, revoke
from store import Conflict, own, report, save

app = FastAPI(title="Employee & HR Wellbeing Portal")


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    # Never echo submitted passwords or private answers in validation messages.
    return JSONResponse({"detail": "Invalid request. Check the submitted fields."}, status_code=422)


@app.get("/health")
def health(db=Depends(connection)):
    db.execute(text("SELECT 1 FROM organizations LIMIT 1"))
    return {"ok": True}


@app.middleware("http")
async def no_cache(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


def current(session: str = Cookie(default=""), db=Depends(connection)):
    user = resolve(db, session)
    if not user:
        raise HTTPException(401, "Please sign in.")
    return user


def allow(role):
    def authorized(user=Depends(current)):
        try:
            require_role(user, role)
        except PermissionError:
            raise HTTPException(403, "Access denied.")
        return user
    return authorized


def profile(user):
    return {key: user[key] for key in ("role", "name", "org")}


@app.post("/api/login", response_model=Profile)
def login(body: Login, response: Response, db=Depends(connection)):
    token = authenticate(db, body.email, body.password)
    if not token:
        raise HTTPException(401, "Invalid email or password.")
    response.set_cookie("session", token, httponly=True, samesite="strict", max_age=28800)
    return profile(resolve(db, token))


@app.get("/api/me", response_model=Profile)
def me(user=Depends(current)):
    return profile(user)


@app.post("/api/logout")
def logout(response: Response, session: str = Cookie(default=""), db=Depends(connection)):
    revoke(db, session)
    response.delete_cookie("session")
    return {"ok": True}


employee = allow("employee")


@app.get("/api/checkins", response_model=History)
def results(user=Depends(employee), db=Depends(connection)):
    return own(db, user["id"])


@app.post("/api/checkins", response_model=History)
def write(body: Entry, user=Depends(employee), db=Depends(connection)):
    try:
        return save(db, user["id"], body.id, body.answers, body.submit)
    except ValueError as error:
        raise HTTPException(422, str(error))
    except Conflict:
        raise HTTPException(409, "This check-in changed or was submitted. Refresh to review it.")


@app.get("/api/dashboard", response_model=Report, response_model_exclude_unset=True)
def dashboard(team: str | None = None, user=Depends(allow("hr")), db=Depends(connection)):
    try:
        return report(db, user["organization_id"], team)
    except ValueError as error:
        raise HTTPException(404, str(error))

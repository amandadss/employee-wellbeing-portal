from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from hashlib import scrypt
from hmac import compare_digest
from secrets import token_hex

START = datetime(2026, 11, 1, tzinfo=timezone.utc)
END = datetime(2026, 12, 1, tzinfo=timezone.utc)


def password_hash(password, salt=None):
    salt = salt or token_hex(16)
    key = scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1)
    return salt + ":" + key.hex()


def matches(password, stored):
    return compare_digest(password_hash(password, stored.split(":")[0]), stored)


def validate(answers, submit):
    if not isinstance(answers, list) or len(answers) != 3:
        raise ValueError("Provide three answers.")
    for value in answers:
        if value is None and not submit:
            continue
        if type(value) is not int or not 0 <= value <= 10:
            raise ValueError("Each question needs a whole number from 0 to 10.")


def one_decimal(number):
    return float(number.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def score(answers):
    validate(answers, True)
    return one_decimal(Decimal(sum(answers)) * 10 / 3)


def require_role(user, role):
    if user["role"] != role:
        raise PermissionError("Access denied.")


def metrics(values):
    # One value per eligible employee. None means no submission this month.
    submitted = [Decimal(str(v)) for v in values if v is not None]
    count = len(submitted)
    result = {
        "eligible": len(values),
        "respondents": count,
        "participation": one_decimal(Decimal(100 * count) / len(values)) if values else None,
    }
    if count >= 5:
        mean = sum(submitted) / count
        result["average"] = one_decimal(mean)
    return result


def dashboard(teams, rows, selected):
    by_team = {team: [] for team in teams}
    if selected is not None and selected not in by_team:
        raise ValueError("Unknown team.")
    for row in rows:
        by_team[row["team"]].append(row["score"])
    visible = [selected] if selected is not None else teams
    total = metrics([value for team in visible for value in by_team[team]])
    # Team rows only need participation, even for large groups.
    breakdown = []
    for team in visible:
        item = metrics(by_team[team])
        item.pop("average", None)
        breakdown.append({"team": team, **item})
    return {"teams": teams, "summary": total, "breakdown": breakdown}

import os
from uuid import uuid4
import pytest


def test_forecast():
    from app.services.forecast import forecast
    from datetime import date, timedelta

    rows = [
        dict(
            date=date(2025, 1, 1) + timedelta(days=i),
            best=150 + i * 2,
            volume=2000,
            effort=8,
        )
        for i in range(25)
    ]
    assert forecast(rows[:10])["method"] == "last session"
    prediction = forecast(rows)
    assert prediction["test_size"] == 5
    assert prediction["mae"] < prediction["baseline_mae"]
    assert prediction["method"] == "ridge regression"
    for row in rows:
        row["best"] = 200
    assert forecast(rows)["method"] == "last session"


@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"), reason="requires migrated test database"
)
def test_lifecycle(monkeypatch):
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.main import app
    from app.database import get_db

    engine = create_engine(os.environ["TEST_DATABASE_URL"])
    with engine.connect() as conn:
        transaction = conn.begin()

        def test_db():
            with Session(conn, join_transaction_mode="create_savepoint") as db:
                yield db

        app.dependency_overrides[get_db] = test_db
        try:
            with (
                TestClient(app, headers={"X-IronIQ": "1"}) as a,
                TestClient(app, headers={"X-IronIQ": "1"}) as b,
            ):
                exercise = {
                    "exercise": "Bench Press",
                    "sets": [dict(weight=185, reps=8, rpe=8)],
                }
                data = dict(name="Push", notes="test", exercises=[exercise])
                creds = dict(username=uuid4().hex, password=uuid4().hex)
                url = "/api/sessions"
                assert a.get(url).status_code == 401
                assert (
                    a.post(
                        "/api/auth/register", json=creds, headers={"X-IronIQ": "0"}
                    ).status_code
                    == 403
                )
                for bad in [dict(username="a!"), dict(password="secret"), dict(password=" " * 12)]:
                    error = a.post("/api/auth/register", json={**creds, **bad})
                    assert error.status_code == 422 and "secret" not in error.text
                created = a.post("/api/auth/register", json=creds)
                assert created.status_code == 201
                cookie = created.headers["set-cookie"].lower()
                assert "httponly" in cookie and "samesite=lax" in cookie
                assert b.post("/api/auth/login", json={**creds, "password": uuid4().hex}).status_code == 401
                assert b.get("/api/analytics/dashboard").status_code == 401
                assert b.post("/api/auth/register", json=creds).status_code == 409
                assert (
                    b.post(
                        "/api/auth/register", json={**creds, "username": uuid4().hex}
                    ).status_code
                    == 201
                )
                res = a.post(url, json=data)
                assert res.status_code == 201, res.text
                path = url + "/" + str(res.json()["id"])
                assert b.get(url).json() == []
                assert (
                    b.get(path).status_code
                    == b.put(path, json=data).status_code
                    == b.delete(path).status_code
                    == 404
                )
                assert b.get("/api/analytics/summary").json()["total_workouts"] == 0
                rec = "/api/recommendations?exercise=Bench%20Press"
                assert b.get(rec).status_code == 404
                assert a.get(rec).json()["recommended_weight"] == 190
                assert a.put(path, json={**data, "name": "  "}).status_code == 422
                assert a.get(path).json()["name"] == "Push"
                exercise["sets"].append(dict(weight=180, reps=5, rpe=9))
                data["name"] = "Edited"
                assert a.put(path, json=data).json()["name"] == "Edited"
                assert len(a.get(path).json()["exercises"][0]["sets"]) == 2
                assert a.get("/api/analytics/summary").json()["weekly_volume"] == 2380
                assert b.get("/api/analytics/dashboard").json()["rows"] == []
                assert a.put("/api/auth/me", json=dict(display_name="Alex", increment=2.5)).status_code == 200
                assert a.get(rec).json()["recommended_weight"] == 187.5
                from datetime import date
                monkeypatch.setattr("app.routers.analytics.today", lambda: date(2025, 3, 10))
                monday = {**data, "workout_date": "2025-03-10"}
                assert a.put(path, json=monday).status_code == 200
                tie = dict(exercise=" bench PRESS ", sets=[dict(weight=185, reps=8, rpe=10)])
                newer = a.post(url, json={**monday, "exercises": [exercise, tie]}).json()
                assert a.get(url).json()[0]["id"] == newer["id"]
                assert a.get(rec).json()["recommended_weight"] == 182.5
                assert a.get(rec).json()["forecast"]["sessions"] == 2
                assert a.get("/api/analytics/summary").json()["weekly_volume"] == 6240
                other = url + "/" + str(newer["id"])
                a.put(other, json={**monday, "workout_date": "2025-03-09"})
                assert a.get("/api/analytics/summary").json()["weekly_volume"] == 2380
                assert a.get(rec).json()["recommended_weight"] == 187.5
                assert a.delete(other).status_code == 204
                assert a.get(rec).json()["forecast"]["sessions"] == 1
                from app.routers.auth import COOKIE, digest
                from app.models import Login
                from sqlalchemy import update
                conn.execute(update(Login).where(Login.digest == digest(a.cookies[COOKIE])).values(expires=1))
                assert a.get(path).status_code == 401
                assert a.post("/api/auth/login", json=creds).status_code == 200
                a.post("/api/auth/logout")
                assert a.get(path).status_code == 401
                assert a.post("/api/auth/login", json=creds).status_code == 200
                assert a.delete(path).status_code == 204
                assert a.get(url).json() == []
                assert a.get(rec).status_code == 404
                assert a.get("/api/analytics/summary").json()["personal_records"] == []
        finally:
            app.dependency_overrides.clear()
            transaction.rollback()

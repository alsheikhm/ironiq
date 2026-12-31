from datetime import date, timedelta, datetime, timezone
from random import Random

import pytest
from pydantic import ValidationError

from app.schemas.session import WorkoutSessionCreate, today
from app.services.forecast import forecast
from app.services.recommendations import calculate_recommended_weight


@pytest.mark.parametrize("change", [
    {"weight": 0}, {"weight": 0.3}, {"weight": 10001}, {"weight": True},
    {"weight": float("inf")}, {"reps": 1.5}, {"reps": 101}, {"reps": 0},
    {"rpe": 0}, {"rpe": 10.5}, {"rpe": 8.2}, {"rpe": float("nan")},
])
def test_bad_set(change):
    item = {"weight": 185, "reps": 8, "rpe": 8, **change}
    with pytest.raises(ValidationError):
        WorkoutSessionCreate(name="Day", exercises=[dict(exercise="Press", sets=[item])])


@pytest.mark.parametrize("change", [
    dict(name=" "), dict(notes="\x00"), dict(exercises=[]),
    dict(exercises=[dict(exercise="Press", sets=[])]),
    dict(workout_date="2025-02-29"), dict(workout_date=0),
    dict(workout_date=str(today() + timedelta(days=1))),
])
def test_bad_workout(change):
    lift = dict(exercise="Press", sets=[dict(weight=185, reps=8, rpe=8)])
    with pytest.raises(ValidationError):
        WorkoutSessionCreate(**{"name": "Day", "exercises": [lift], **change})


@pytest.mark.parametrize("hour,day", [(4, 9), (5, 10)])
def test_chicago_after_dst(monkeypatch, hour, day):
    class Clock(datetime):
        @classmethod
        def now(cls, tz):
            return datetime(2025, 3, 10, hour, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr("app.schemas.session.datetime", Clock)
    assert today() == date(2025, 3, day)


@pytest.mark.parametrize("weight,rpe,expected", [
    (9999, 8, 10000), (185, 8, 187.5), (185, 9, 185), (2, 10, 2), (3, 10, 0.5),
])
def test_limits(weight, rpe, expected):
    assert calculate_recommended_weight(weight, rpe, 2.5) == expected


def histories():
    rng = Random(42)
    for kind in ["increasing", "flat", "declining", "noisy", "irregular", "outlier", "short"]:
        day = date(2024, 1, 1)
        rows = []
        for i in range(19 if kind == "short" else 32):
            day += timedelta(days=[0, 2, 7, 1][i % 4] if kind == "irregular" else 3)
            best = 200 + i
            if kind == "flat":
                best = 200
            elif kind == "declining":
                best = 200 - i
            elif kind == "noisy":
                best = 200 + rng.randint(-10, 10)
            elif kind == "outlier" and i == 28:
                best += 100
            rows.append(dict(date=day, best=best, volume=best * 5, effort=8))
        yield kind, rows


@pytest.mark.parametrize("kind,rows", list(histories()))
def test_selection(kind, rows):
    result = forecast(rows)
    if kind == "short":
        assert "mae" not in result and result["estimate"] == 218
        return
    assert result["test_size"] == 7
    deltas = [abs(b["best"] - a["best"]) for a, b in zip(rows[-8:], rows[-7:])]
    assert result["baseline_mae"] == round(sum(deltas) / 7, 2)
    assert result["baseline_rmse"] == round((sum(x*x for x in deltas) / 7)**0.5, 2)
    if kind in ("increasing", "declining", "irregular"):
        assert result["estimate"] == (168 if kind == "declining" else 232)
        assert result["mae"] == result["rmse"] == 0
    if kind == "flat":
        assert result["method"] == "last session"


def test_missing_feature_and_threshold():
    rows = next(histories())[1][:20]
    assert forecast(rows)["test_size"] == 5
    del rows[2]["volume"]
    assert forecast(rows)["method"] == "last session"


if __name__ == "__main__":
    for kind, rows in histories():
        print(kind, forecast(rows))

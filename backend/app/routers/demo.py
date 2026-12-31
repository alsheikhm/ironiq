"""A read-only journal generated without a database connection or a login."""

from datetime import timedelta, datetime, timezone
from functools import lru_cache

from fastapi import APIRouter

from app.models import WorkoutExercise, WorkoutSession, WorkoutSet
from app.routers.analytics import dashboard
from app.routers.recommendations import plan
from app.schemas.session import today

router = APIRouter(tags=["demo"])
LIFTS = {"Bench press": 0, "Barbell row": 40, "Overhead press": 80}


def sample(day, i):
    session = WorkoutSession(
        id=i, name="Upper body", notes="", created_at=datetime.combine(
            day, datetime.min.time(), timezone.utc
        ), workout_date=day
    )
    for j, (name, offset) in enumerate(LIFTS.items(), 1):
        lift = WorkoutExercise(id=i * 10 + j, exercise=name, exercise_order=j)
        weight = 150 + 2 * i + [0, 4, -2, 1, 0][i % 5] - offset
        lift.sets = [
            WorkoutSet(id=lift.id * 10 + 1, set_number=1, weight=weight, reps=6, rpe=8),
            WorkoutSet(id=lift.id * 10 + 2, set_number=2, weight=weight - 5, reps=5, rpe=8.5),
        ]
        session.exercises.append(lift)
    return session


@lru_cache(maxsize=1)
def example(day):
    rows = [sample(day - timedelta(days=3 * (22 - i)), i) for i in range(22, -1, -1)]
    return {**dashboard(rows), "plans": {lift: plan(lift, rows, 5) for lift in LIFTS}}


@router.get("/api/demo")
def demo():
    return example(today())

from datetime import timedelta
from fastapi import APIRouter, Depends
from app.schemas.session import today
from app.routers.sessions import get_sessions
from app.models import WorkoutSet
from app.schemas.analytics import (
    AnalyticsSummary,
    PersonalRecord,
)


router = APIRouter(
    prefix="/api/analytics",
    tags=["analytics"],
)


@router.get(
    "/summary",
    response_model=AnalyticsSummary,
)
def get_analytics_summary(sessions=Depends(get_sessions)):
    now = today()
    week_start = now - timedelta(days=now.weekday())
    weekly_sessions = [s for s in sessions if week_start <= s.workout_date <= now]
    weekly_volume = sum(
        workout_set.training_volume
        for workout_session in weekly_sessions
        for exercise in workout_session.exercises
        for workout_set in exercise.sets
    )

    best_by_exercise: dict[
        str,
        tuple[str, WorkoutSet],
    ] = {}

    for workout_session in sessions:
        for exercise in workout_session.exercises:
            exercise_key = exercise.exercise.strip().lower()

            for workout_set in exercise.sets:
                current_record = best_by_exercise.get(exercise_key)

                if (
                    current_record is None
                    or workout_set.estimated_1rm > current_record[1].estimated_1rm
                ):
                    best_by_exercise[exercise_key] = (
                        exercise.exercise,
                        workout_set,
                    )

    personal_records = [
        PersonalRecord(
            exercise=exercise_name,
            weight=workout_set.weight,
            reps=workout_set.reps,
            estimated_1rm=(workout_set.estimated_1rm),
        )
        for (
            exercise_name,
            workout_set,
        ) in best_by_exercise.values()
    ]

    personal_records.sort(
        key=lambda record: record.estimated_1rm,
        reverse=True,
    )

    best_estimated_1rm = personal_records[0].estimated_1rm if personal_records else None

    return AnalyticsSummary(
        total_workouts=len(sessions),
        workouts_this_week=len(weekly_sessions),
        weekly_volume=round(
            weekly_volume,
            1,
        ),
        best_estimated_1rm=(best_estimated_1rm),
        personal_records=(personal_records),
    )


@router.get("/dashboard")
def dashboard(sessions=Depends(get_sessions)):
    from app.schemas.session import WorkoutSessionResponse

    return {
        "stats": get_analytics_summary(sessions),
        "rows": [WorkoutSessionResponse.model_validate(row) for row in sessions],
    }

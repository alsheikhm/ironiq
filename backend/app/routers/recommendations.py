from app.schemas.recommendation import RecommendationResponse
from fastapi import APIRouter, Depends, HTTPException
from app.routers.auth import current_user
from app.routers.sessions import get_sessions
from app.services.forecast import forecast
from app.services.recommendations import (
    build_recommendation_reason,
    calculate_recommended_weight,
)

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


@router.get("", response_model=RecommendationResponse, response_model_exclude_none=True)
@router.get(
    "/{exercise}",
    response_model=RecommendationResponse,
    response_model_exclude_none=True,
)
def get_recommendation(
    exercise: str, sessions=Depends(get_sessions), user=Depends(current_user)
):
    return plan(exercise, sessions, user.increment)


def plan(exercise, sessions, increment):
    history = []
    for session in reversed(sessions):
        sets = [
            s
            for ex in session.exercises
            if ex.exercise.strip().lower() == exercise.strip().lower()
            for s in ex.sets
        ]
        if not sets:
            continue
        top = max(sets, key=lambda item: (item.estimated_1rm, item.rpe))
        history.append(
            dict(
                date=session.workout_date,
                best=top.estimated_1rm,
                volume=sum(s.training_volume for s in sets),
                effort=sum(s.rpe for s in sets) / len(sets),
            )
        )
    if not history:
        raise HTTPException(404, "No sessions for this exercise.")
    weight = calculate_recommended_weight(top.weight, top.rpe, increment)
    reason = build_recommendation_reason(top.rpe)
    if weight == top.weight and (top.rpe <= 8 or top.rpe > 9):
        reason = "Hold this weight because the adjustment would exceed the supported range."
    return dict(
        exercise=exercise,
        current_weight=top.weight,
        reps=top.reps,
        rpe=top.rpe,
        reason=reason,
        recommended_weight=weight,
        forecast=forecast(history),
    )

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from app.database import get_db
from app.models import User, WorkoutSession, WorkoutExercise, WorkoutSet
from app.routers.auth import current_user
from app.schemas.session import WorkoutSessionCreate, WorkoutSessionResponse

router = APIRouter(prefix="/api/sessions", tags=["workout sessions"])


def owned(user):
    return (
        select(WorkoutSession)
        .where(WorkoutSession.user_id == user.id)
        .options(
            selectinload(WorkoutSession.exercises).selectinload(WorkoutExercise.sets)
        )
        .order_by(WorkoutSession.workout_date.desc(), WorkoutSession.id.desc())
    )


def lookup(
    session_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    row = db.scalar(owned(user).where(WorkoutSession.id == session_id))
    if not row:
        raise HTTPException(404, "Workout not found.")
    return row


def save(row, data, db):
    row.name = data.name
    row.workout_date = data.workout_date
    row.notes = data.notes
    # The form submits a complete replacement. Children are owned by this session.
    row.exercises = []
    for i, exercise in enumerate(data.exercises, 1):
        entry = WorkoutExercise(exercise=exercise.exercise, exercise_order=i)
        for j, item in enumerate(exercise.sets, 1):
            entry.sets.append(WorkoutSet(set_number=j, **item.model_dump()))
        row.exercises.append(entry)
    db.add(row)
    db.commit()
    return row


@router.post("", status_code=201, response_model=WorkoutSessionResponse)
def create(
    data: WorkoutSessionCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    return save(WorkoutSession(user_id=user.id), data, db)


@router.get("", response_model=list[WorkoutSessionResponse])
def get_sessions(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(owned(user)).all()


@router.get("/{session_id}", response_model=WorkoutSessionResponse)
def get_session(row: WorkoutSession = Depends(lookup)):
    return row


@router.put("/{session_id}", response_model=WorkoutSessionResponse)
def update(
    data: WorkoutSessionCreate,
    row: WorkoutSession = Depends(lookup),
    db: Session = Depends(get_db),
):
    return save(row, data, db)


@router.delete("/{session_id}", status_code=204)
def delete_session(
    row: WorkoutSession = Depends(lookup), db: Session = Depends(get_db)
):
    db.delete(row)
    db.commit()
    return Response(status_code=204)

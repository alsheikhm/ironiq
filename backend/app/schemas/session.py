from datetime import date, datetime
from zoneinfo import ZoneInfo
from pydantic import BaseModel, ConfigDict, Field, field_validator


def today():
    return datetime.now(ZoneInfo("America/Chicago")).date()


class Input(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True, allow_inf_nan=False, extra="forbid"
    )

    @field_validator("*", mode="before")
    @classmethod
    def validate_text(cls, value):
        if isinstance(value, str) and "\x00" in value:
            raise ValueError("Remove null characters.")
        return value


class WorkoutSetCreate(Input):
    weight: float = Field(strict=True, gt=0, le=10000, multiple_of=0.5)
    reps: int = Field(strict=True, gt=0, le=100)
    rpe: float = Field(strict=True, ge=1, le=10, multiple_of=0.5)


class WorkoutExerciseCreate(Input):
    exercise: str = Field(min_length=1, max_length=100)
    sets: list[WorkoutSetCreate] = Field(min_length=1, max_length=50)


class WorkoutSessionCreate(Input):
    name: str = Field(min_length=1, max_length=100)
    workout_date: date = Field(default_factory=today)
    notes: str = Field(default="", max_length=2000)
    exercises: list[WorkoutExerciseCreate] = Field(min_length=1, max_length=40)

    @field_validator("workout_date", mode="before")
    @classmethod
    def calendar_date(cls, value):
        if not isinstance(value, str) or len(value) != 10 or value[4:5] != "-":
            raise ValueError("Use YYYY-MM-DD.")
        return value

    @field_validator("workout_date")
    @classmethod
    def check_date(cls, value):
        if value > today():
            raise ValueError("Choose today or a previous date (Chicago time).")
        return value


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class WorkoutSetResponse(Output):
    id: int
    set_number: int
    weight: float
    reps: int
    rpe: float
    training_volume: float
    estimated_1rm: float


class WorkoutExerciseResponse(Output):
    id: int
    exercise: str
    exercise_order: int
    sets: list[WorkoutSetResponse]


class WorkoutSessionResponse(Output):
    id: int
    name: str
    created_at: datetime
    workout_date: date
    notes: str
    exercises: list[WorkoutExerciseResponse]

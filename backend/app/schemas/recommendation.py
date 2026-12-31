from pydantic import BaseModel


class RecommendationResponse(BaseModel):
    exercise: str
    current_weight: float
    recommended_weight: float
    reps: int
    rpe: float
    reason: str
    forecast: "Forecast"


class Forecast(BaseModel):
    method: str
    estimate: float
    required: int
    sessions: int
    test_size: int | None = None
    mae: float | None = None
    rmse: float | None = None
    baseline_rmse: float | None = None
    baseline_mae: float | None = None


RecommendationResponse.model_rebuild()

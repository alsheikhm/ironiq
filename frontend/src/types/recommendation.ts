export interface Recommendation {
  exercise: string;
  current_weight: number;
  recommended_weight: number;
  reps: number;
  rpe: number;
  reason: string;
  forecast: {
    method: string;
    estimate: number;
    required: number;
    sessions: number;
    test_size?: number;
    mae?: number;
    rmse?: number;
    baseline_rmse?: number;
    baseline_mae?: number;
  };
}

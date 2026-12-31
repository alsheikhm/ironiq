import { request } from "./client";
import type { AnalyticsSummary } from "../types/analytics";
import type { Recommendation } from "../types/recommendation";
import type { WorkoutSession } from "../types/session";

interface Overview {
  stats: AnalyticsSummary;
  rows: WorkoutSession[];
  plans?: Record<string, Recommendation>;
}
export const overview = () => request<Overview>("analytics/dashboard");
export const demoOverview = () => request<Overview>("demo");

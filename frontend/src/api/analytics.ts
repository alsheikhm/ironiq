import { request } from "./client";
import type { AnalyticsSummary } from "../types/analytics";
export const summary = () => request<AnalyticsSummary>("analytics/summary");

import { request } from "./client";
import type { Recommendation } from "../types/recommendation";
export const recommendation = (name: string) =>
  request<Recommendation>(
    "recommendations?exercise=" + encodeURIComponent(name),
  );

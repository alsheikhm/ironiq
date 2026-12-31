import { request } from "./client";
import type { WorkoutSession, WorkoutSessionCreate } from "../types/session";
export const sessions = () => request<WorkoutSession[]>("sessions");
export const session = (id: string) =>
  request<WorkoutSession>("sessions/" + id);
export const save = (data: WorkoutSessionCreate, id?: string) =>
  request<WorkoutSession>(
    id ? "sessions/" + id : "sessions",
    id ? "PUT" : "POST",
    data,
  );
export const remove = (id: number) => request<void>("sessions/" + id, "DELETE");

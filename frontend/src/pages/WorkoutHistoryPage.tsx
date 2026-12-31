import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { useLoad } from "../api/client";
import { sessions, remove } from "../api/sessions";
export default function WorkoutHistoryPage() {
  const { data, error, setData } = useLoad(sessions);
  const { state } = useLocation();
  const [query, search] = useState("");
  const [from, start] = useState("");
  const [to, end] = useState("");
  const [problem, fail] = useState("");
  if (!data) return <p>{error || "Loading history…"}</p>;
  const results = data.filter(
    (s) =>
      (!from || s.workout_date >= from) &&
      (!to || s.workout_date <= to) &&
      [s.name, s.notes, ...s.exercises.map((x) => x.exercise)].some((text) =>
        text.toLowerCase().includes(query.trim().toLowerCase()),
      ),
  );
  return (
    <div className="narrow stack">
      <h1>Workout history</h1>
      {state?.saved && data.some(s => s.id === state.saved) && <p role="status">Workout saved.</p>}
      <div className="card stack">
        <label>
          Search
          <input
            type="search"
            placeholder="Workout, lift or note"
            value={query}
            onChange={(e) => search(e.target.value)}
          />
        </label>
        <div className="pair">
          <label>
            From
            <input
              type="date"
              value={from}
              onChange={(e) => start(e.target.value)}
            />
          </label>
          <label>
            Through
            <input
              type="date"
              value={to}
              onChange={(e) => end(e.target.value)}
            />
          </label>
        </div>
        {(query || from || to) && (
          <button className="quiet" onClick={() => { search(""); start(""); end(""); }}>
            Clear filters
          </button>
        )}
      </div>
      {problem && <p role="alert">{problem}</p>}
      {!results.length && (
        <p>
          {!data.length
            ? "Log your first workout to see it here."
            : from > to && to
              ? "Choose an end date on or after the start."
              : "No workouts match these filters."}
        </p>
      )}
      {results.map((s) => (
        <article className="card stack" key={s.id}>
          <div className="row">
            <h2>{s.name}</h2>
            <small>{s.workout_date}</small>
          </div>
          {s.exercises.map((ex) => (
            <div key={ex.id}>
              <b>{ex.exercise}</b>
              {ex.sets.map((item) => (
                <div className="row line" key={item.id}>
                  <span>
                    {item.weight} lb × {item.reps}
                  </span>
                  <small>
                    RPE {item.rpe} · Est. max {item.estimated_1rm} lb
                  </small>
                </div>
              ))}
            </div>
          ))}
          {s.notes && <p className="notes">{s.notes}</p>}
          <div className="row">
            <Link to={"/workouts/" + s.id + "/edit"}>Edit workout</Link>
            <Link to={"/workouts/" + s.id + "/copy"}>Duplicate</Link>
            <button
              className="quiet danger"
              onClick={async () => {
                if (
                  !confirm(
                    "Permanently delete " + s.name + " and all its sets?",
                  )
                )
                  return;
                try {
                  await remove(s.id);
                  setData((prev) => prev?.filter((x) => x.id !== s.id));
                  fail("");
                } catch (e) {
                  fail((e as Error).message);
                }
              }}
            >
              Delete
            </button>
          </div>
        </article>
      ))}
    </div>
  );
}

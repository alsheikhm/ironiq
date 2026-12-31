import { useState, useCallback, useRef } from "react";
import { Link, useNavigate, useParams, useBlocker, useBeforeUnload } from "react-router-dom";
import { session, save } from "../api/sessions";
import { useLoad } from "../api/client";
import type { WorkoutSession } from "../types/session";

const today = () =>
  new Intl.DateTimeFormat("sv-SE", { timeZone: "America/Chicago" }).format(
    new Date(),
  );
const exercise = () => ({
  exercise: "",
  sets: [{ weight: "", reps: "", rpe: "" }],
});
export default function LogWorkoutPage({ copy = false }: { copy?: boolean }) {
  const { id } = useParams();
  const load = useCallback(
    () => (id ? session(id) : Promise.resolve(null)),
    [id],
  );
  const { data, error } = useLoad<WorkoutSession | null>(load);
  return data === undefined ? (
    <p>{error || "Opening workout…"}</p>
  ) : (
    <Editor initial={data} duplicate={copy} />
  );
}
function Editor({ initial, duplicate }: { initial: WorkoutSession | null; duplicate: boolean }) {
  const navigate = useNavigate();
  const dirty = useRef(false);
  useBlocker(() => dirty.current && !window.confirm("Discard unsaved changes?"));
  useBeforeUnload((event) => {
    if (dirty.current) event.preventDefault();
  });
  const [items, setItems] = useState(() =>
    initial
      ? initial.exercises.map((ex) => ({
          exercise: ex.exercise,
          sets: ex.sets.map((s) => ({
            weight: String(s.weight),
            reps: String(s.reps),
            rpe: String(s.rpe),
          })),
        }))
      : [exercise()],
  );
  const [busy, setBusy] = useState(false);
  const [error, fail] = useState("");
  function change(edit: (copy: typeof items) => void) {
    dirty.current = true;
    const copy = structuredClone(items);
    edit(copy);
    setItems(copy);
  }
  return (
    <form
      className="stack narrow"
      onChange={() => { dirty.current = true; }}
      onSubmit={async (e) => {
        e.preventDefault();
        if (busy) return;
        const fields = new FormData(e.currentTarget);
        setBusy(true);
        fail("");
        try {
          const saved = await save(
            {
              name: String(fields.get("name")),
              notes: String(fields.get("notes")),
              workout_date: String(fields.get("date")),
              exercises: items.map((ex) => ({
                exercise: ex.exercise,
                sets: ex.sets.map((s) => ({
                  weight: Number(s.weight),
                  reps: Number(s.reps),
                  rpe: Number(s.rpe),
                })),
              })),
            },
            duplicate ? undefined : initial?.id.toString(),
          );
          dirty.current = false;
          navigate("/workouts/history", { replace: true, state: { saved: saved.id } });
        } catch (e) {
          fail((e as Error).message);
          setBusy(false);
        }
      }}
    >
      <h1>{duplicate ? "Duplicate workout" : initial ? "Edit workout" : "Log workout"}</h1>
      <div className="card stack">
        <div className="pair">
          <label>
            Workout name
            <input
              name="name"
              required
              maxLength={100}
              defaultValue={initial?.name}
              placeholder="Upper body"
            />
          </label>
          <label>
            Training date
            <input
              name="date"
              type="date"
              required
              defaultValue={duplicate ? today() : initial?.workout_date ?? today()}
              max={today()}
            />
          </label>
        </div>
        <label>
          Notes
          <textarea
            name="notes"
            maxLength={2000}
            defaultValue={initial?.notes}
            placeholder="How did the session feel?"
          />
        </label>
      </div>
      <small>
        Rate perceived exertion (RPE) from 1 to 10. At 8 you could do about two
        more reps. At 10 you have none left.
      </small>
      {items.map((ex, i) => (
        <section className="card stack" key={i}>
          <div className="row">
            <label>
              Exercise {i + 1}
              <input
                required
                maxLength={100}
                value={ex.exercise}
                placeholder="Bench press"
                onChange={(e) =>
                  change((c) => {
                    c[i].exercise = e.target.value;
                  })
                }
              />
            </label>
            {items.length > 1 && (
              <button
                className="quiet danger"
                type="button"
                onClick={() => change((c) => c.splice(i, 1))}
              >
                Remove
              </button>
            )}
          </div>
          <div className="sets">
            <small>Set</small>
            <small>Lb</small>
            <small>Reps</small>
            <small>RPE</small>
          </div>
          {ex.sets.map((s, j) => (
            <div key={j} className="sets">
              <b>{j + 1}</b>
              {(["weight", "reps", "rpe"] as const).map((k) => (
                <input
                  key={k}
                  aria-label={
                    k + " for exercise " + (i + 1) + " set " + (j + 1)
                  }
                  type="number"
                  inputMode={k === "reps" ? "numeric" : "decimal"}
                  value={s[k]}
                  required
                  step={k === "reps" ? 1 : 0.5}
                  min={k === "weight" ? 0.5 : 1}
                  max={k === "weight" ? 10000 : k === "reps" ? 100 : 10}
                  onChange={(e) =>
                    change((c) => {
                      c[i].sets[j][k] = e.target.value;
                    })
                  }
                />
              ))}
              <button
                className="quiet"
                type="button"
                aria-label={"Remove set " + (j + 1) + " from exercise " + (i + 1)}
                disabled={ex.sets.length === 1}
                onClick={() => change((c) => c[i].sets.splice(j, 1))}
              >
                ×
              </button>
            </div>
          ))}
          <button
            type="button"
            className="quiet"
            disabled={ex.sets.length >= 50}
            onClick={() =>
              change((c) => c[i].sets.push({ ...ex.sets[ex.sets.length - 1] }))
            }
          >
            + Add set
          </button>
        </section>
      ))}
      <button
        type="button"
        className="quiet"
        disabled={items.length >= 40}
        onClick={() => change((c) => c.push(exercise()))}
      >
        + Add exercise
      </button>
      {error && <p role="alert">{error}</p>}
      <div className="row">
        <Link to="/workouts/history">Cancel</Link>
        <button disabled={busy}>
          {initial && !duplicate ? "Save changes" : "Save workout"}
        </button>
      </div>
    </form>
  );
}

import { lazy, Suspense, useCallback, useState } from "react";
import { Link } from "react-router-dom";
import MetricCard from "../components/MetricCard";
import { useLoad } from "../api/client";
import type { Recommendation } from "../types/recommendation";
import { overview, demoOverview } from "../api/analytics";
import { recommendation } from "../api/recommendations";
const ProgressChart = lazy(() => import("../components/ProgressChart"));
function Plan({ lift }: { lift: string }) {
  const load = useCallback(() => recommendation(lift), [lift]);
  const { data, error } = useLoad(load);
  if (!data) return <p>{error || "Checking recent sets…"}</p>;
  return <Suggestion lift={lift} data={data} />;
}
function Suggestion({lift, data}: {lift: string; data: Recommendation}) {
  const f = data.forecast;
  return (
    <aside className="card dark stack">
      <div className="tag">Next working set</div>
      <h2>{lift}</h2>
      <div className="target">
        {data.recommended_weight} <small>lb × {data.reps}</small>
      </div>
      <p>
        Last top set · {data.current_weight} lb × {data.reps} at RPE {data.rpe}
      </p>
      <p>{data.reason}</p>
      <hr />
      <div className="row">
        <b>Next estimated 1RM</b>
        <b>{f.estimate} lb</b>
      </div>
      <small>
        Based on {f.method}.{" "}
        {f.sessions < f.required
          ? f.sessions +
            " of " +
            f.required +
            " sessions logged for model evaluation."
          : f.sessions + " sessions (minimum " + f.required + "). Compared on the latest " + f.test_size + "."}
      </small>
      {f.test_size && (
        <details>
          <summary>Forecast accuracy</summary>
          <p>
            Average absolute error in lb · Ridge {f.mae}, last session{" "}
            {f.baseline_mae}. RMSE gives more weight to large misses · Ridge{" "}
            {f.rmse}, last session {f.baseline_rmse} lb. Lower is better.
            These sessions help choose the method. Future errors may differ.
          </p>
        </details>
      )}
    </aside>
  );
}
export default function DashboardPage({ name, demo = false }: { name: string; demo?: boolean }) {
  const { data, error } = useLoad(demo ? demoOverview : overview);
  const [choice, select] = useState("");
  const [volume, toggle] = useState(false);
  if (!data) return <p>{error || "Loading training data…"}</p>;
  const {stats, rows, plans} = data;
  const records = stats.personal_records;
  const lift = choice || records[0]?.exercise;
  return (
    <div className="stack">
      <div className="row">
        <div>
          <div className="tag">{demo ? "Read-only demo · Synthetic workouts" : "Training overview"}</div>
          <h1>Welcome, {name}</h1>
        </div>
        {!demo && <Link to="/workouts/history">View history →</Link>}
      </div>
      <div className="metrics">
        <MetricCard title="Total workouts" value={stats.total_workouts} />
        <MetricCard title="This week" value={stats.workouts_this_week} />
        <MetricCard
          title="Weekly volume"
          value={stats.weekly_volume.toLocaleString() + " lb"}
        />
        <MetricCard
          title="Best estimated 1RM"
          value={
            stats.best_estimated_1rm ? stats.best_estimated_1rm + " lb" : "—"
          }
        />
      </div>
      {lift ? (
        <>
          <div className="grid">
            <section className="card stack">
              <div className="row">
                <h2>Lift progress</h2>
                <select
                  aria-label="Select exercise"
                  value={lift}
                  onChange={(e) => select(e.target.value)}
                >
                  {records.map((r) => (
                    <option key={r.exercise}>{r.exercise}</option>
                  ))}
                </select>
              </div>
              <div className="switch">
                {["Estimated 1RM", "Volume"].map((metric, i) => (
                  <button
                    key={metric}
                    aria-pressed={volume === Boolean(i)}
                    onClick={() => toggle(Boolean(i))}
                  >
                    {metric}
                  </button>
                ))}
              </div>
              <Suspense fallback={<p>Loading chart…</p>}>
                <ProgressChart
                  sessions={rows}
                  exercise={lift}
                  volume={volume}
                />
              </Suspense>
              <small>
                {volume
                  ? "Total weight lifted per workout in pounds, summed across all sets."
                  : "Best estimated one-rep max per workout in pounds, based on weight and reps. High-rep estimates are less reliable."}
              </small>
            </section>
            {plans ? <Suggestion lift={lift} data={plans[lift]} /> : <Plan key={lift} lift={lift} />}
          </div>
          <section className="card">
            <h2>Personal records</h2>
            {records.map((r) => (
              <div key={r.exercise} className="record line">
                <b>{r.exercise}</b>
                <span>
                  {r.weight} lb × {r.reps}
                </span>
                <span>Est. {r.estimated_1rm} lb</span>
              </div>
            ))}
          </section>
        </>
      ) : (
        <section className="card dark stack">
          <h2>Your first lift starts here.</h2>
          <p>
            Log one set to unlock your progress chart and working weight
            suggestion.
          </p>
          <Link className="button" to="/workouts/new">
            Log first workout →
          </Link>
        </section>
      )}
    </div>
  );
}

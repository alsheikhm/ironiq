import { useState, useEffect } from "react";
import {
  Link,
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";
import Navbar, { Brand } from "./components/Navbar";
import DashboardPage from "./pages/DashboardPage";
import LogWorkoutPage from "./pages/LogWorkoutPage";
import WorkoutHistoryPage from "./pages/WorkoutHistoryPage";
import { request, type Account } from "./api/client";

function AccountForm({
  user,
  update,
}: {
  user: Account | null;
  update: (u: Account | null) => void;
}) {
  const [register, toggle] = useState(false);
  const [error, fail] = useState("");
  const [busy, wait] = useState(false);
  const [saved, mark] = useState(false);
  const navigate = useNavigate();
  const action = user
    ? "Save profile"
    : register
      ? "Create account"
      : "Sign in";
  return (
    <div className={user ? "narrow" : "welcome"}>
      {!user && (
        <div>
          <Brand />
          <h1>
            Every set
            <br />
            tells a story.
          </h1>
          <p>
            Log your lifts, track personal records and plan your next session.
          </p>
          <Link className="button preview" to="/demo">Try demo →</Link>
          <small>Read-only · 23 synthetic workouts</small>
        </div>
      )}
      <form
        className="card stack"
        onChange={() => mark(false)}
        onSubmit={async (e) => {
          e.preventDefault();
          const fields = Object.fromEntries(new FormData(e.currentTarget));
          wait(true);
          fail("");
          try {
            const account = await request<Account>(
              user ? "auth/me" : register ? "auth/register" : "auth/login",
              user ? "PUT" : "POST",
              fields,
            );
            update(account);
            mark(true);
          } catch (e) {
            fail((e as Error).message);
          } finally {
            wait(false);
          }
        }}
      >
        <h2>
          {user
            ? "Training profile"
            : register
              ? "Get started"
              : "Welcome back"}
        </h2>
        {user ? (
          <>
            <p>@{user.username}</p>
            <label>
              Display name
              <input
                required
                name="display_name"
                maxLength={60}
                defaultValue={user.display_name}
              />
            </label>
            <label>
              Weight increment (lb)
              <input
                type="number"
                name="increment"
                required
                min=".5"
                max="10"
                step=".5"
                defaultValue={user.increment}
              />
            </label>
            <small>
              How much to adjust your working weight when effort changes.
            </small>
          </>
        ) : (
          <>
            <label>
              Username
              <input
                required
                name="username"
                autoComplete="username"
                pattern="[A-Za-z0-9_]{3,32}"
                title="3–32 letters, digits or underscores"
              />
            </label>
            <label>
              Password
              <input
                name="password"
                required
                minLength={12}
                maxLength={128}
                type="password"
                autoComplete={register ? "new-password" : "current-password"}
              />
            </label>
            {register && (
              <small>
                Use 3–32 letters, digits or underscores for your username and
                12–128 characters for your password.
              </small>
            )}
          </>
        )}
        {error && <p role="alert">{error}</p>}
        {user && saved && <p role="status">Profile saved.</p>}
        <button disabled={busy}>{action}</button>
        <button
          disabled={busy}
          className="quiet"
          type="button"
          onClick={async () => {
            if (!user) {
              toggle(!register);
              fail("");
              return;
            }
            try {
              await request("auth/logout", "POST");
              update(null);
              navigate("/", { replace: true });
            } catch (e) {
              fail((e as Error).message);
            }
          }}
        >
          {user
            ? "Sign out"
            : register
              ? "Already registered? Sign in"
              : "Create account"}
        </button>
      </form>
    </div>
  );
}
export default function App() {
  const [user, setUser] = useState<Account | null>();
  const [error, fail] = useState("");
  const { pathname } = useLocation();
  const [demoOnly, setDemoOnly] = useState(false);
  const isDemo = pathname === "/demo" || demoOnly;
  useEffect(() => {
    let active = true;
    function expired() {
      if (active) setUser(null);
    }
    if (isDemo) return;
    window.addEventListener("signedout", expired);
    request<{ demo_only: boolean }>("config")
      .then(({ demo_only }) => {
        if (demo_only && active) setDemoOnly(true);
        return demo_only || !active ? null : request<Account>("auth/me");
      })
      .then((u) => {
        if (active) setUser(u);
      })
      .catch((e) => {
        if (active) fail(e.message);
      });
    return () => {
      active = false;
      window.removeEventListener("signedout", expired);
    };
  }, [isDemo]);
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  if (isDemo) return (
    <>
      <header><div className="bar"><Brand />{demoOnly ? <a href="https://github.com/alsheikhm/ironiq">Source code →</a> : <Link to="/">Exit demo →</Link>}</div></header>
      <main><DashboardPage name="Alex" demo /></main>
    </>
  );
  if (user === undefined) return <main>{error || "Opening IronIQ…"}</main>;
  if (!user)
    return (
      <main>
        <AccountForm user={null} update={setUser} />
      </main>
    );
  return (
    <>
      <Navbar />
      <main>
        <Routes>
          <Route
            path="/dashboard"
            element={<DashboardPage name={user.display_name} />}
          />
          <Route path="/workouts/new" element={<LogWorkoutPage key="new" />} />
          <Route
            path="/workouts/:id/edit"
            element={<LogWorkoutPage key={pathname} />}
          />
          <Route path="/workouts/:id/copy" element={<LogWorkoutPage key={pathname} copy />} />
          <Route path="/workouts/history" element={<WorkoutHistoryPage />} />
          <Route
            path="/profile"
            element={<AccountForm user={user} update={setUser} />}
          />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </main>
    </>
  );
}

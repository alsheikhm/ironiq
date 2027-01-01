# IronIQ

IronIQ helps lifters log workouts, track personal records and plan their next session. It uses the effort you report to suggest a working weight. For each lift, it also tests whether a regression model can forecast your next estimated one-rep max more accurately than repeating your last result.

[Run locally](#run-locally) · [Forecast evaluation](docs/evaluation.md) · [Setup and migration](docs/setup.md) · [Test workflow](.github/workflows/ci.yml)

![IronIQ dashboard showing the bench press trend, next working set and personal records](docs/dashboard.png)

[Mobile view](docs/mobile.png) · Both screenshots use synthetic training data.

## Run locally

With Git and Docker Compose installed, run the following in a terminal.

```sh
git clone https://github.com/alsheikhm/ironiq.git
cd ironiq
docker compose up --build
```

If you already have the repository, run just the last command from its root. Once the containers start, open one of these local pages.

- **[Read-only demo](http://127.0.0.1:8000/demo)** — Explore 23 synthetic workouts without signing in. Switch between bench press, barbell row and overhead press. Open **Forecast accuracy** to compare the two prediction methods.
- **[Personal journal](http://127.0.0.1:8000/)** — Create an account, log a workout and set your preferred weight increment in Profile.
- **[Interactive API reference](http://127.0.0.1:8000/docs)** — Inspect request schemas and responses. Write requests require the `X-IronIQ: 1` header, which the React client adds automatically.

Compose runs PostgreSQL 16 in a separate container. Its credentials are for local development only. Press Ctrl+C and run `docker compose down` to stop the stack. Keep the named volume to retain workouts.

**Using an existing Postgres.app database?** Follow the [macOS setup and backup guide](docs/setup.md) before migrating. Workouts from the original single-user schema stay unassigned until a local administrator confirms ownership.

## From one set to the next

In the demo, the latest top bench press set is **192 lb × 6 at RPE 8**. RPE is a 1–10 rating of perceived exertion. Here’s how the dashboard gets three different numbers from that training history.

| Dashboard value | Demo result | How IronIQ gets it |
| --- | ---: | --- |
| Estimated one-rep max (1RM) for this set | 230.4 lb | The Epley formula gives `192 × (1 + 6/30)`. A single rep uses its recorded weight. |
| Next working set | 197 lb × 6 | RPE 8 triggers the demo's 5 lb increment, keeping the same rep target. |
| Forecast for the next session | 236.4 lb | A regression model estimates the change in the best 1RM for this lift from one workout to the next. |

The working-set rule uses the set with the highest estimated 1RM in the latest workout containing that lift. A tie favors the higher RPE, then the first set logged. For workouts on the same date, the higher session ID comes first.

| Top set RPE | Working weight adjustment |
| --- | --- |
| 8 or lower | Add one increment, capped at 10,000 lb |
| Above 8 through 9 | Keep the weight |
| Above 9 | Subtract one increment if the result stays positive |

### Logging and reviewing workouts

- Log multiple exercises and sets with a training date and notes. Adding a set copies the previous values. Duplicate an entire workout to repeat a session on a new date.
- Search names, lifts and notes, filter by inclusive dates, and edit or delete workouts. The form warns before discarding unsaved changes.
- Compare a lift's best estimated 1RM with its training volume over time. Volume sums `weight × reps` across sets. Weeks start on Monday in Chicago.
- Track personal records by exercise. Matching ignores case and surrounding spaces. Repeated entries for a lift in one workout contribute to the same session total.

## How IronIQ selects a forecast

The baseline predicts that the next workout will match the last one. IronIQ uses this prediction until the user has logged **20 sessions for that exercise**.

1. **Build one row per session.** pandas combines the best estimated 1RM, total volume, mean RPE, change since the previous session, days since that session and a trailing three-session average of the best estimated 1RM.
2. **Predict the next change.** Each row uses information available through that workout. A scikit-learn pipeline fits `StandardScaler` and Ridge regression (`alpha=5`) on the earlier rows. The predicted change is added to the current best estimate.
3. **Compare against the baseline.** Both methods predict the same recent sessions in chronological order. IronIQ reserves the last quarter of labeled examples, rounded down, with a minimum of five. The fitted parameters stay fixed during this comparison.
4. **Select the method.** Ridge must achieve a strictly lower mean absolute error (MAE). If it wins, IronIQ refits it on all labeled examples and forecasts from the latest row. A tie, a higher error or an invalid final estimate falls back to the last result.

In the demo's bench press history, Ridge missed by **2.31 lb** on average over the last five predictions. Repeating the previous result missed by **4.32 lb**. The dashboard also reports root mean squared error (RMSE), which gives large misses more weight.

These synthetic sessions helped choose the method. Measuring accuracy on real lifters would require separate future workouts. High-rep sets and logging errors can also distort the underlying 1RM estimates.

[Forecast implementation](backend/app/services/forecast.py) · [Reproducible synthetic scenarios and results](docs/evaluation.md)

## Architecture

```mermaid
flowchart LR
  UI[React + TypeScript] -->|JSON and session cookie| API[FastAPI + Pydantic]
  API -->|SQLAlchemy and Psycopg| DB[(PostgreSQL)]
  API --> S[Set calculations and RPE rules]
  API --> M[pandas and scikit-learn]
```

- **[Web client](frontend/src/pages)** — React Router handles navigation between the dashboard, workout editor, history and profile. Recharts loads when the progress chart is needed. Vite proxies API calls during development. In the Docker image, FastAPI serves the compiled frontend and API on one origin.
- **[Accounts](backend/app/routers/auth.py)** — Argon2 hashes passwords. A seven-day HttpOnly cookie holds a random session token. PostgreSQL stores its SHA-256 digest. Signing out invalidates the session.
- **[Workout storage](backend/app/routers/sessions.py)** — Queries filter by the signed-in user's ID. Each workout contains ordered exercises, each with ordered sets. An edit replaces those child records in one transaction. [Alembic migrations](backend/migrations/versions) manage the schema and indexes.
- **[Analytics](backend/app/routers/analytics.py)** — The dashboard endpoint returns totals, records and workout history together. The [recommendation endpoint](backend/app/routers/recommendations.py) computes a plan on demand for the selected lift. Both use the account's saved sessions, so corrections to earlier workouts feed into subsequent calculations.

## Development

After [native setup](docs/setup.md), run these from the repository root. Keep the API and UI in separate terminals and stop each with Ctrl+C.

| Command | Purpose |
| --- | --- |
| `make doctor` | Check Node, npm, PostgreSQL and Python dependencies |
| `make api` | Start Uvicorn on 127.0.0.1:8000 |
| `make ui` | Start Vite on localhost:5173 with the same-origin API proxy |
| `make test` | Migrate a dedicated TEST_DATABASE_URL ending in _test, run pytest and ESLint |
| `make build` | Type-check and bundle the React app |

[GitHub Actions](.github/workflows/ci.yml) runs the [backend tests](backend/tests) against PostgreSQL, checks the frontend and builds the Docker image. [Playwright](tests/browser.py) then exercises the running container, including account isolation, workout edits, recovery from a failed save, chart controls and layout checks at eight widths from 320 to 1440 pixels. Use a disposable database for browser tests because they write synthetic accounts and workouts.

## Deployment

The [Render blueprint](render.yaml) sets `DEMO_ONLY=true`. In this mode, FastAPI omits the account and workout routes. The [demo](backend/app/routers/demo.py) generates its data in memory and uses the same analytics and forecast functions as the journal. The container still needs PostgreSQL for migrations and health checks.

Public account hosting would require additional safeguards, including rate limits, account recovery, monitoring and tested backups. The current dashboard loads a user's full history. Pagination and caching forecasts per lift would reduce repeated work for larger journals.

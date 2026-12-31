# IronIQ

A strength journal that connects a set you logged today to your next workout. Track sets, compare lifts over time and see whether a personalized forecast beats repeating your last result.

![IronIQ dashboard with training totals, bench press trend, working set and estimated max](docs/dashboard.png)

[Mobile view](docs/mobile.png) · Both screenshots use 23 synthetic workouts.

## Try it

With Docker Compose installed, run this in the repository root.

```sh
docker compose up --build
```

Open the [read-only demo](http://127.0.0.1:8000/demo) to explore 23 synthetic sessions without credentials. [Create a local account](http://127.0.0.1:8000) to log your own workouts. Compose starts a separate PostgreSQL 16 database with a persistent volume. Stop with Ctrl+C and run `docker compose down` to remove the containers. Keep the volume to retain your data. The included password is for isolated local development only.

**Already have workouts in Postgres.app?** Use the [Mac setup, backup and migration guide](docs/setup.md) for an existing database. It also covers manual commands, ownership assignment, testing and hosting.

## What to explore

1. Log Bench press at 185 lb for 8 reps with RPE 8. RPE means perceived effort on a 1–10 scale. Add another set or exercise, a training date and notes.
2. Search by name, lift or notes and filter by inclusive dates. Duplicate a workout to reuse its sets. Edit a set and check how the chart and personal record respond.
3. Switch between volume and estimated one-rep max (1RM). Weekly totals begin Monday in Chicago. Weight is in pounds. Exercise matching ignores case and surrounding spaces.
4. Change your increment in Profile. With the default 5 lb increment, that first set suggests 190 lb for 8 reps. The separately displayed estimated max is 234.3 lb.

## How the numbers work

- **Volume** sums weight × reps. A single rep uses the recorded weight as its estimated max. Multiple reps use the Epley estimate, weight × (1 + reps / 30). High-rep estimates can be unreliable.
- **Working set** uses the best estimated set from the latest session for a lift. Session ID breaks same-day ties. Equal estimated maxima favor higher RPE, then the first set in logging order. RPE at or below 8 adds one increment, above 8 through 9 holds, and above 9 subtracts one increment when the result stays positive. This is a rule. Adjust based on actual readiness.
- **Forecast** estimates the next session's best estimated 1RM. Each account and exercise has its own history. Below 20 sessions it repeats the last result. With enough history, pandas constructs features from current best, training volume, average RPE, recent change, days since the previous session and a trailing three-session average.
- **Evaluation** uses the oldest examples to fit a scaler and Ridge regression to predict the next change. The most recent quarter of labeled examples (at least five) tests one-step predictions. The model must beat the last-value baseline on mean absolute error (MAE) before refitting on all labeled history. A nonpositive forecast also falls back. RMSE gives larger errors more weight. These are model-selection results on a small historical sample, with no independent accuracy claim. See the [synthetic evaluation](docs/evaluation.md) for reproducible results and limitations.

## Architecture

```mermaid
flowchart LR
  UI[React + TypeScript] -->|JSON and session cookie| API[FastAPI + Pydantic]
  API -->|SQLAlchemy and Psycopg| DB[(PostgreSQL)]
  API --> S[Set calculations and RPE rules]
  API --> M[pandas and scikit-learn]
```

- frontend/src/pages contains the dashboard, workout form and history. Recharts loads on demand. frontend/src/api/client.ts handles HTTP errors and expired logins.
- backend/app/routers handles accounts, session ownership, analytics and recommendations. Each user can have many logins and workouts. A workout owns ordered exercises and each exercise owns ordered sets. Saving an edit replaces its children in one transaction.
- backend/app/services contains calculations and forecasting. backend/migrations tracks schema changes with Alembic.
- Passwords use Argon2. A seven-day HttpOnly cookie carries a random token. PostgreSQL stores a digest. Sign-out invalidates that token. Writes require the X-IronIQ header with value 1. The React client adds it automatically. See [API schemas](http://127.0.0.1:8000/docs) while the API runs.

## Development

After [native setup](docs/setup.md), run these from the repository root. Keep the API and UI in separate terminals and stop each with Ctrl+C.

| Command | Purpose |
| --- | --- |
| `make doctor` | Check Node, npm, PostgreSQL and Python dependencies |
| `make api` | Start Uvicorn on 127.0.0.1:8000 |
| `make ui` | Start Vite on localhost:5173 with the same-origin API proxy |
| `make test` | Migrate a dedicated TEST_DATABASE_URL ending in _test, run pytest and ESLint |
| `make build` | Type-check and bundle the React app |

GitHub Actions exercises PostgreSQL, TypeScript, Docker and a Playwright browser flow. The [operations guide](docs/setup.md) includes local equivalents. The Render example defaults to a read-only demo. Public account hosting would require abuse prevention, recovery, privacy controls, monitoring and tested backups.

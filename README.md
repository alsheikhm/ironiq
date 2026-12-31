# IronIQ

A strength journal that connects a set you logged today to your next workout. Track sets, compare lifts over time and see whether a personalized forecast beats repeating your last result.

![IronIQ dashboard with training totals, bench press trend, working set and estimated max](docs/dashboard.webp)

[Mobile view](docs/mobile.webp) · Both screenshots use 23 synthetic workouts.

## Try it

With Docker Compose installed, run this in the repository root.

```sh
docker compose up --build
```

Open [IronIQ](http://127.0.0.1:8000), create an account and log a workout. Compose starts a separate PostgreSQL 16 database with a persistent volume. Stop with Ctrl+C and run `docker compose down` to remove the containers. Keep the volume to retain your data. The included password is for isolated local development only.

**Already have workouts in Postgres.app?** Follow the native setup below to use your existing database.

## Native setup on macOS

Use Python 3.13 or 3.14, Node 24 and a running PostgreSQL server. The examples assume a checkout in `~/Developer/ironiq`. If you use Postgres.app and the PostgreSQL commands are missing, run this in the terminal that needs them.

```sh
export PATH="/Applications/Postgres.app/Contents/Versions/latest/bin:$PATH"
```

### Terminal 1 · API

Stop any old API server with Ctrl+C. Open the repository in VS Code and use its integrated terminal.

```sh
cd ~/Developer/ironiq/backend
test -d .venv || python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
```

Open `backend/.env` in VS Code. Preserve your existing DATABASE_URL if it already works. Otherwise replace your_username with your local PostgreSQL role and save. Keep SECURE_COOKIE=false for local HTTP. Never commit this file.

- For a new installation, run `createdb ironiq` once.
- For an existing installation, **back up the database before migrating**. Verify the connection matches the database in .env. Adjust the database name, host and role if necessary. Stop here if the backup or verification fails.

```sh
backup="$HOME/ironiq-$(date +%Y%m%d-%H%M%S).dump"
pg_dump -Fc -f "$backup" ironiq && pg_restore -l "$backup" | head
```

Now apply the schema and start FastAPI.

```sh
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

Check [health](http://127.0.0.1:8000/health). Leave this terminal running. The migration supports an empty database or the previous single-user workout_sessions / workout_exercises / workout_sets schema. It assigns Chicago calendar dates from existing timestamps. It leaves any separate legacy_workouts archive untouched. Rollback requires a backup to preserve ownership.

### Terminal 2 · interface

```sh
cd ~/Developer/ironiq/frontend
npm ci
npm run dev
```

Open the URL printed by Vite, normally [localhost:5173](http://localhost:5173). Vite proxies /api to port 8000. Keep the same browser hostname while signed in. Create your account and save your password safely. There is no password reset flow.

### Terminal 3 · one-time history assignment

Skip this on a fresh database. Existing sessions stay hidden until assigned by the local database administrator. Only proceed if **all unassigned workouts belong to one person**. Replace USERNAME with that person's registered username.

```sh
cd ~/Developer/ironiq/backend
source .venv/bin/activate
python -m app.assign_history USERNAME
```

Check the count and type the displayed username to confirm. Refresh History. No public endpoint can claim old sessions.

On later days, start PostgreSQL, activate the backend environment and launch Uvicorn in Terminal 1. Run npm run dev in Terminal 2. Use Ctrl+C in each to stop, then deactivate in active Python shells.

## What to explore

1. Log Bench press at 185 lb for 8 reps with RPE 8. RPE means perceived effort on a 1–10 scale. Add another set or exercise, a training date and notes.
2. Find the workout by date, name, lift or notes. Edit a set and check how the chart and personal record respond.
3. Switch between volume and estimated one-rep max (1RM). Weekly totals begin Monday in Chicago. Weight is in pounds. Exercise matching ignores case and surrounding spaces.
4. Change your increment in Profile. With the default 5 lb increment, that first set suggests 190 lb for 8 reps. The separately displayed estimated max is 234.3 lb.

## How the numbers work

- **Volume** sums weight × reps. A single rep uses the recorded weight as its estimated max. Multiple reps use the Epley estimate, weight × (1 + reps / 30). High-rep estimates can be unreliable.
- **Working set** uses the best estimated set from the latest session for a lift. RPE at or below 8 adds one increment, above 8 through 9 holds, and above 9 subtracts one increment when the result stays positive. This is a rule. Adjust based on actual readiness.
- **Forecast** estimates the next session's best estimated 1RM. Each account and exercise has its own history. Below 20 sessions it repeats the last result. With enough history, pandas constructs features from current best, training volume, average RPE, recent change, days since the previous session and a trailing three-session average.
- **Evaluation** uses the oldest examples to fit a scaler and Ridge regression to predict the next change. The most recent quarter of labeled examples (at least five) tests one-step predictions. The model must beat the last-value baseline on mean absolute error (MAE) before refitting on all labeled history. A nonpositive forecast also falls back. RMSE gives larger errors more weight. These are model-selection results on a small historical sample, with no independent accuracy claim. Tests use synthetic histories.

## Architecture

```mermaid
flowchart LR
  UI[React + TypeScript] -->|JSON and session cookie| API[FastAPI + Pydantic]
  API -->|SQLAlchemy and Psycopg| DB[(PostgreSQL)]
  API --> S[Set calculations and RPE rules]
  API --> M[pandas and scikit-learn]
```

- frontend/src/pages contains the dashboard, workout form and history. Recharts loads on demand. frontend/src/api/client.ts handles HTTP errors and expired logins.
- backend/app/routers handles accounts, session ownership, analytics and recommendations. A workout owns ordered exercises and sets. Saving an edit replaces its children in one transaction.
- backend/app/services contains calculations and forecasting. backend/migrations tracks schema changes with Alembic.
- Passwords use Argon2. A seven-day HttpOnly cookie carries a random token. PostgreSQL stores a digest. Sign-out invalidates that token. Writes require the X-IronIQ header with value 1. The React client adds it automatically. See [API schemas](http://127.0.0.1:8000/docs) while the API runs.

## Verification

From the backend terminal with the virtual environment active, create a dedicated disposable test database once. Substitute your PostgreSQL role if different from your Mac username.

```sh
createdb ironiq_test
export TEST_DATABASE_URL="postgresql+psycopg://$(whoami)@localhost:5432/ironiq_test"
DATABASE_URL="$TEST_DATABASE_URL" python -m alembic upgrade head
DATABASE_URL="$TEST_DATABASE_URL" python -m pytest -q
```

The account integration test skips without TEST_DATABASE_URL. It verifies ownership across two accounts, session editing, validation, analytics and sign-out. Run `npm run lint && npm run build` in frontend after npm ci.

GitHub Actions also builds the Docker image and runs tests/browser.py with Playwright against a disposable instance. This script **writes sample data**. It registers an account, exercises the mobile workflow, loads synthetic histories and checks chart controls at desktop width.

## Deployment

The Dockerfile builds the React bundle and serves it from FastAPI on one origin. The container migrates PostgreSQL before starting Uvicorn. Run one instance during migrations. Set DATABASE_URL to a private PostgreSQL connection string, set SECURE_COOKIE=true behind HTTPS and check /health. The optional render.yaml describes a web service and database. Review pricing and configuration before provisioning. Use a separate deployment database.

Before opening registration to the general public, add authentication rate limits, account recovery, monitoring and scheduled backups. The dashboard currently reads the full history and fits a small model on demand. For larger histories, paginate the journal and cache forecasts per exercise with invalidation after edits.

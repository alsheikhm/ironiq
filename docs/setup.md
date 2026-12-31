# Local operations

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
umask 077
pg_dump -h localhost -p 5432 -U "$(whoami)" -Fc -f "$backup" ironiq && pg_restore -l "$backup"
```

For a recovery drill, create a **new** empty database with a unique name. Restore with the same local role, compare row counts, verify dates and run the migration there before upgrading the original. Never restore over a live database.

```sh
copy="iron_restore_$(date +%Y%m%d%H%M%S)"
createdb -h localhost "$copy" && pg_restore -h localhost -e -d "$copy" "$backup"
DATABASE_URL="postgresql+psycopg://$(whoami)@localhost:5432/$copy" python -m alembic upgrade head
```

Now apply the schema and start FastAPI.

```sh
python -m alembic upgrade head
python -m uvicorn app.main:app --reload --no-access-log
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

## Verification

From the backend terminal with the virtual environment active, create a dedicated disposable test database once. Substitute your PostgreSQL role if different from your Mac username.

```sh
createdb ironiq_test
export TEST_DATABASE_URL="postgresql+psycopg://$(whoami)@localhost:5432/ironiq_test"
DATABASE_URL="$TEST_DATABASE_URL" python -m alembic upgrade head
DATABASE_URL="$TEST_DATABASE_URL" python -m pytest -q
```

Database integration tests skip without TEST_DATABASE_URL. They verify ownership across two accounts, session editing, validation, analytics and sign-out. Run `npm run lint && npm run build` in frontend after npm ci.

GitHub Actions also builds the Docker image and runs tests/browser.py with Playwright against a disposable instance. This script **writes sample data**. It registers an account, exercises the mobile workflow, loads synthetic histories and checks chart controls at desktop width.

## Deployment

The Dockerfile builds the React bundle and serves it from FastAPI on one origin. The container migrates PostgreSQL before starting Uvicorn. Run one instance during migrations. Set DATABASE_URL to a private PostgreSQL connection string, set SECURE_COOKIE=true behind HTTPS and check /health. The optional render.yaml describes a web service and database. Review pricing and configuration before provisioning. Use a separate deployment database.

Before opening registration to the general public, add authentication rate limits, account recovery, monitoring and scheduled backups. The Render blueprint sets DEMO_ONLY=true to omit account and workout routes. Leave it enabled for any public preview. Keep database access private, run restore drills and avoid personal data in logs. The dashboard currently reads the full history and fits a small model on demand. For larger histories, paginate the journal and cache forecasts per exercise with invalidation after edits.

## Run Playwright locally

Stop any other API on port 8000. Use a dedicated disposable database migrated above. Build the frontend first. In the backend terminal with the virtual environment active, run

```sh
python -m pip install playwright
python -m playwright install chromium
DATABASE_URL="$TEST_DATABASE_URL" python -m uvicorn app.main:app --no-access-log
```

In a separate terminal at the root, run

```sh
IRON_BROWSER_URL=http://127.0.0.1:8000 backend/.venv/bin/python tests/browser.py
```

For development coverage, start Vite against that same disposable API and substitute http://localhost:5173. Never target a personal database. The script creates two accounts and synthetic workout data. The workflow runs the compiled version inside Docker.

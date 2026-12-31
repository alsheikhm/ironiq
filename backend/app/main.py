from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from app.database import engine
from app.routers import auth, analytics, sessions, recommendations

app = FastAPI(title="IronIQ API")


@app.middleware("http")
async def protect(request: Request, call_next):
    # A custom header requires cross-origin browsers to preflight. No CORS origins are enabled.
    if (
        request.method in {"POST", "PUT", "DELETE", "PATCH"}
        and request.headers.get("x-ironiq") != "1"
    ):
        return JSONResponse({"detail": "Missing X-IronIQ header."}, 403)
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


for module in (auth, sessions, analytics, recommendations):
    app.include_router(module.router)


@app.get("/health")
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT user_id FROM workout_sessions LIMIT 0"))
    return {"status": "ok"}


dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if (dist / "index.html").is_file():
    app.mount("/assets", StaticFiles(directory=dist / "assets"))

    @app.get("/", include_in_schema=False)
    @app.get("/dashboard", include_in_schema=False)
    @app.get("/profile", include_in_schema=False)
    @app.get("/workouts/{path:path}", include_in_schema=False)
    def SPA():
        return FileResponse(dist / "index.html")

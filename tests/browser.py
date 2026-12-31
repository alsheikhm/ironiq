"""Run against a disposable local database. Creates an account and synthetic sessions."""

from playwright.sync_api import sync_playwright
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import uuid, os

url = "http://127.0.0.1:8000"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
    page = b.new_page(viewport={"width": 390, "height": 844})
    page.set_default_timeout(12000)
    errors = []
    page.on("pageerror", lambda e: errors.append(e.stack))
    page.on("dialog", lambda d: d.accept())
    page.goto(url)
    click = lambda name: page.get_by_text(name, exact=True).first.click()
    fill = lambda key, value: page.get_by_label(
        key, exact=key == "Exercise 1"
    ).first.fill(value)
    user = "Alex" + uuid.uuid4().hex[:7]
    pw = uuid.uuid4().hex
    click("Create account")
    fill("Username", user)
    fill("Password", pw)
    click("Create account")
    click("Log first workout →")
    fill("Workout name", "Push")
    fill("Notes", "Felt good")
    fill("Exercise 1", "Bench press")
    for k, v in [("weight", "165"), ("reps", "5"), ("rpe", "8")]:
        fill(k + " for", v)
    click("+ Add set")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    click("Save workout")
    click("Edit workout")
    fill("Workout name", "Push day")
    click("Save changes")
    page.get_by_text("Push day").wait_for()
    fill("Search", "missing")
    page.get_by_text("No workouts match these filters.").wait_for()
    fill("Search", "bench")
    click("Delete")
    page.get_by_text("Log your first workout to see it here.").wait_for()
    click("Profile")
    fill("Display name", "Alex")
    click("Save profile")
    page.get_by_text("Profile saved.").wait_for()
    click("Sign out")
    fill("Username", user)
    fill("Password", pw)
    click("Sign in")
    page.get_by_text("Welcome, Alex").wait_for()
    print("mobile lifecycle passed")
    today = datetime.now(ZoneInfo("America/Chicago")).date()
    for i in range(23):
        w = 150 + 2 * i + [0, 4, -2, 1, 0][i % 5]
        exercises = [
            dict(
                exercise=lift,
                sets=[
                    dict(weight=w - d, reps=6, rpe=8),
                    dict(weight=w - d - 5, reps=5, rpe=8.5),
                ],
            )
            for lift, d in [
                ("Bench press", 0),
                ("Barbell row", 40),
                ("Overhead press", 80),
            ]
        ]
        r = page.request.post(
            url + "/api/sessions",
            data=dict(
                name="Upper body",
                workout_date=str(today - timedelta(days=(22 - i) * 3)),
                exercises=exercises,
            ),
            headers={"X-IronIQ": "1"},
        )
        assert r.ok, r.text()
    page.reload()
    page.get_by_text("Forecast accuracy").wait_for(timeout=18000)
    page.wait_for_selector(".recharts-area")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    page.set_viewport_size({"width": 1360, "height": 1040})

    assert not errors, errors
    click("Volume")
    page.get_by_label("Select exercise").select_option("Barbell row")
    page.get_by_role("heading", name="Barbell row").wait_for()
    print("Dashboard passed")
    b.close()

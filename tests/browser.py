"""Run against a disposable local database. Creates an account and synthetic sessions."""

from playwright.sync_api import sync_playwright
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import uuid, os

url = os.environ["IRON_BROWSER_URL"]
assert url in {"http://127.0.0.1:8000", "http://localhost:5173"}
widths = [320, 375, 390, 430, 768, 1024, 1280, 1440]


def layouts(page, label):
    for width in widths:
        page.set_viewport_size({"width": width, "height": 960})
        page.wait_for_timeout(120)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (label, width)
        if os.getenv("CAPTURE") and width in (390, 1440):
            page.screenshot(path=f".ironiq-private/{label}-{width}.png", full_page=True)
    page.set_viewport_size({"width": 390, "height": 844})

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
    page = b.new_page(viewport={"width": 390, "height": 844})
    page.set_default_timeout(12000)
    errors = []
    page.on("pageerror", lambda e: errors.append(e.stack))
    page.on("dialog", lambda d: d.accept())
    page.on("response", lambda r: errors.append((r.status, r.url.split("?")[0]))
            if r.status >= 400 and not (r.status == 401 and r.url.endswith("/auth/me")) else None)
    page.on("console", lambda m: errors.append(m.text)
            if m.type in ("warning", "error") and "401" not in m.text else None)
    page.on("requestfailed", lambda r: errors.append(r.failure)
            if r.failure != "net::ERR_ABORTED" else None)
    page.goto(url)
    click = lambda name: page.get_by_text(name, exact=True).first.click()
    fill = lambda key, value: page.get_by_label(
        key, exact=key == "Exercise 1"
    ).first.fill(value)
    click("Try demo →")
    page.wait_for_selector(".recharts-area", timeout=30000)
    layouts(page, "demo")
    click("Exit demo →")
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
    click("+ Add exercise")
    fill("Exercise 2", "Squat")
    for k, v in [("weight", "100"), ("reps", "5"), ("rpe", "9")]:
        fill(k + " for exercise 2", v)
    fill("Exercise 2", "X" * 100)
    layouts(page, "form")
    fill("Exercise 2", "Squat")
    # Simulate a rejected write without losing the form. No request reaches Postgres.
    page.route("**/api/sessions", lambda route: route.fulfill(
        status=200, content_type="application/json", body="null"
    ))
    click("Save workout")
    page.get_by_role("alert").wait_for()
    assert page.get_by_label("Workout name").input_value() == "Push"
    page.unroute("**/api/sessions")
    click("Save workout")
    page.get_by_text("Workout saved.").wait_for()
    click("Dashboard")
    page.get_by_text("2,150 lb").wait_for()
    page.get_by_text("192.5 lb", exact=True).first.wait_for()
    assert "170" in page.locator(".target").inner_text()
    click("History")
    click("Duplicate")
    page.get_by_text("Duplicate workout").wait_for()
    click("Cancel")
    click("Edit workout")
    fill("Workout name", "Push day")
    fill("Notes", "Felt great")
    fill("weight for exercise 1 set 2", "160")
    click("Save changes")
    page.get_by_text("Push day").wait_for()
    fill("Search", "felt")
    page.locator("article").wait_for()
    day = page.locator("article small").first.inner_text()
    fill("From", day)
    fill("Through", day)
    page.locator("article").wait_for()
    click("Clear filters")
    fill("Search", "missing")
    page.get_by_text("No workouts match these filters.").wait_for()
    fill("Search", "bench")
    click("Delete")
    page.get_by_text("Log your first workout to see it here.").wait_for()
    click("Profile")
    fill("Display name", "Alex")
    fill("Weight increment", "2.5")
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

    assert "194.5" in page.locator(".target").inner_text()
    layouts(page, "dashboard")
    page.set_viewport_size({"width": 1360, "height": 1040})

    assert not errors, errors
    click("Volume")
    page.get_by_label("Select exercise").select_option("Barbell row")
    page.get_by_role("heading", name="Barbell row").wait_for()
    page.goto(url + "/workouts/history")
    page.locator("article").first.wait_for()
    page.go_back()
    page.get_by_text("Forecast accuracy").wait_for()
    page.go_forward()
    page.locator("article").first.wait_for()
    click("Profile")
    click("Sign out")
    click("Create account")
    fill("Username", "Other" + uuid.uuid4().hex[:7])
    fill("Password", uuid.uuid4().hex)
    click("Create account")
    page.get_by_text("Your first lift starts here.").wait_for()
    assert not errors, errors
    print("Dashboard, navigation and account isolation passed")
    b.close()

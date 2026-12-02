"""Isolated browser smoke test for the complete YojanaMitra stack.

Starts FastAPI and Next.js on disposable ports with a temporary SQLite database,
checks the main citizen, catalogue, authentication, admin and mobile chat flows,
then terminates both servers. The development database is never touched.

Run from the repository root:
    backend/venv/bin/python3 docs/build/smoke_test.py
"""

from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request
import uuid
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
API_PORT = int(os.environ.get("YM_E2E_API_PORT", "8010"))
WEB_PORT = int(os.environ.get("YM_E2E_WEB_PORT", "3000"))
BASE = os.environ.get("YM_BASE", f"http://127.0.0.1:{WEB_PORT}")


def wait_for(url: str, timeout: float = 60) -> None:
    deadline = time.time() + timeout
    last_error: Exception | None = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status < 500:
                    return
        except Exception as exc:  # server is still starting
            last_error = exc
        time.sleep(0.25)
    raise RuntimeError(f"Timed out waiting for {url}: {last_error}")


def stop(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=8)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def login(page, email: str) -> None:
    page.goto(f"{BASE}/login", wait_until="networkidle")
    page.fill("#email", email)
    page.fill("#password", "Yojana@123")
    page.locator("form button[type=submit]").click()
    page.wait_for_load_state("networkidle")


def route_api(context) -> None:
    """Send browser API calls to the disposable backend, bypassing the dev proxy."""
    prefix = f"{BASE}/backend-api/"

    def reroute(route) -> None:
        if route.request.url.startswith(prefix):
            path = route.request.url[len(prefix):]
            route.continue_(url=f"http://127.0.0.1:{API_PORT}/{path}")
        else:
            route.continue_()

    context.route(f"{BASE}/backend-api/**", reroute)


def run_browser() -> None:
    browser_errors: list[str] = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        route_api(context)
        page = context.new_page()
        page.set_default_timeout(30_000)
        page.on("pageerror", lambda error: browser_errors.append(f"pageerror: {error}"))
        page.on(
            "console",
            lambda message: browser_errors.append(f"console: {message.text}")
            if message.type == "error" and "/_next/hmr" not in message.text else None,
        )

        # Anonymous citizen: extraction → confirmation → deterministic verdict.
        page.goto(BASE, wait_until="networkidle")
        expect(page.get_by_role("heading", name=re.compile("schemes you may be eligible", re.I))).to_be_visible()
        page.fill(
            "#situation",
            "I am a farmer in Gujarat with 3 vigha of land and I do not pay income tax",
        )
        page.get_by_role("button", name="Continue").click()
        expect(page.locator("#confirm-facts section")).to_be_visible()
        page.get_by_role("button", name=re.compile("this is correct", re.I)).click()
        expect(page.get_by_text(re.compile("Reference number", re.I))).to_be_visible()
        expect(page.locator("#result code")).to_have_text(re.compile(r"^[0-9A-HJKMNP-TV-Z]{26}$"))

        # Grounded multilingual catalogue chat.
        page.get_by_role("button", name="Ask YojanaMitra").click()
        chat_input = page.get_by_placeholder(re.compile("Ask anything"))
        chat_input.fill("बिहार में छात्र के लिए योजना बताओ")
        page.get_by_role("button", name="Send").click()
        expect(page.get_by_text("BR-CCC", exact=True)).to_be_visible()
        page.get_by_role("button", name="Close assistant").click()

        # Public catalogue filtering must not leak another state's schemes.
        page.goto(f"{BASE}/schemes", wait_until="networkidle")
        page.get_by_role("combobox", name="Filter by state").select_option("BR")
        expect(page.get_by_text("BR-CCC", exact=True)).to_be_visible()
        expect(page.get_by_text("GJ-SFS", exact=True)).to_have_count(0)

        # Sign-in failures must be actionable: a 429 shows a live countdown and
        # a down/proxied API never leaks a raw JSON parse error to the citizen.
        resilience = context.new_page()
        resilience.set_default_timeout(30_000)
        login_pattern = f"{BASE}/backend-api/api/v1/auth/login"

        def rate_limited(route):
            route.fulfill(
                status=429,
                headers={"Content-Type": "application/json", "Retry-After": "45"},
                body='{"detail":"Too many sign-in attempts. Please wait 45 seconds and try again."}',
            )

        context.route(login_pattern, rate_limited)
        resilience.goto(f"{BASE}/login", wait_until="networkidle")
        resilience.fill("#email", "citizen@yojanamitra.in")
        resilience.fill("#password", "Yojana@123")
        resilience.locator("form button[type=submit]").click()
        expect(resilience.get_by_text(re.compile("Too many sign-in attempts", re.I))).to_be_visible()
        expect(resilience.get_by_role("button", name=re.compile("Try again in \\d+s"))).to_be_disabled()
        context.unroute(login_pattern, rate_limited)

        def api_down(route):
            route.abort("connectionrefused")

        context.route(login_pattern, api_down)
        resilience.reload(wait_until="networkidle")
        resilience.fill("#email", "citizen@yojanamitra.in")
        resilience.fill("#password", "Yojana@123")
        resilience.locator("form button[type=submit]").click()
        expect(resilience.get_by_text(re.compile("Cannot reach the YojanaMitra server", re.I))).to_be_visible()
        expect(resilience.get_by_role("button", name="Check server again")).to_be_visible()
        context.unroute(login_pattern, api_down)
        resilience.close()

        # Registration + editable profile: register in the browser, then clear
        # the optional mobile number and verify the saved value.
        register_context = browser.new_context(viewport={"width": 1280, "height": 800})
        route_api(register_context)
        register_page = register_context.new_page()
        register_page.set_default_timeout(30_000)
        register_page.goto(f"{BASE}/login", wait_until="networkidle")
        register_page.get_by_role("button", name=re.compile("Create account", re.I)).click()
        register_page.fill("#name", "Smoke Registration")
        register_page.fill("#email", f"smoke-{uuid.uuid4().hex[:8]}@example.in")
        register_page.fill("#password", "Yojana@123")
        register_page.fill("#mobile", "98765 43210")
        register_page.locator("form button[type=submit]").click()
        expect(register_page).to_have_url(re.compile(r"/$"))
        register_page.goto(f"{BASE}/profile", wait_until="networkidle")
        expect(register_page.get_by_text("98765 43210", exact=True)).to_be_visible()
        register_page.get_by_role("button", name="Edit").click()
        register_page.fill("#p-mobile", "")
        register_page.get_by_role("button", name="Save changes").click()
        expect(register_page.get_by_text("Profile saved.", exact=True)).to_be_visible()
        mobile_row = register_page.locator("dl > div").filter(has_text=re.compile("Mobile number", re.I)).first
        expect(mobile_row.locator("dd")).to_have_text("Not added yet")
        register_context.close()

        # Seeded citizen authentication and profile route.
        login(page, "citizen@yojanamitra.in")
        expect(page).to_have_url(re.compile(r"/$"))
        page.goto(f"{BASE}/profile", wait_until="networkidle")
        expect(page.get_by_text("citizen@yojanamitra.in", exact=False).first).to_be_visible()

        # Signed-in eligibility checks must carry the citizen session. This is
        # the regression that previously produced "eligibility check failed".
        page.goto(BASE, wait_until="networkidle")
        page.fill(
            "#situation",
            "I am a farmer in Gujarat with 3 vigha of land and I do not pay income tax",
        )
        page.get_by_role("button", name="Continue").click()
        expect(page.locator("#confirm-facts section")).to_be_visible()
        page.get_by_role("button", name=re.compile("this is correct", re.I)).click()
        expect(page.get_by_text(re.compile("Reference number", re.I))).to_be_visible()
        expect(page.locator("#result code")).to_have_text(re.compile(r"^[0-9A-HJKMNP-TV-Z]{26}$"))

        # Complete an application assistant flow and reach the consent-gated
        # supervised portal-filling controls (the extension itself is tested
        # separately with a real Manifest V3 service worker).
        created_application = page.evaluate("""async () => {
          const token = window.localStorage.getItem('ym_token');
          const response = await fetch('/backend-api/api/v1/applications', {
            method: 'POST',
            headers: {'Content-Type': 'application/json', Authorization: `Bearer ${token}`},
            body: JSON.stringify({scheme_code: 'PM-KISAN'}),
          });
          return {status: response.status, body: await response.json()};
        }""")
        assert created_application["status"] == 200, created_application
        page.goto(f"{BASE}/schemes", wait_until="networkidle")
        page.locator('button[title="Open the application assistant"]').first.click()
        expect(page.get_by_text("Application assistant", exact=True)).to_be_visible()
        for filled, answer in enumerate(
            ("Gujarat", "01-01-1990", "farmer", "3 vigha", "no"), start=5
        ):
            page.get_by_label("Your answer").fill(answer)
            page.get_by_role("button", name="Send answer").click()
            expect(page.get_by_text(f"{filled} of 9 details complete", exact=True)).to_be_visible()
        expect(page.get_by_text("Supervised official-portal filling", exact=True)).to_be_visible()
        expect(page.get_by_text(re.compile("portal-extension folder", re.I))).to_be_visible()
        page.get_by_role("button", name="Close").click()

        # Administrator authentication and protected console.
        admin_context = browser.new_context(viewport={"width": 1280, "height": 800})
        route_api(admin_context)
        admin_page = admin_context.new_page()
        admin_page.set_default_timeout(30_000)
        admin_page.on("pageerror", lambda error: browser_errors.append(f"admin pageerror: {error}"))
        login(admin_page, "admin@yojanamitra.in")
        expect(admin_page).to_have_url(re.compile(r"/admin$"))
        expect(admin_page.get_by_text("Department console", exact=True)).to_be_visible()
        expect(admin_page.get_by_role("button", name="Applications")).to_be_visible()
        expect(admin_page.get_by_role("heading", name="Users and activity")).to_be_visible()

        # Admin creates and inspects a user through the responsive management UI.
        admin_page.get_by_role("button", name="Create user").click()
        create_dialog = admin_page.get_by_role("dialog", name="Create a user")
        create_dialog.get_by_label("Full name").fill("Browser Smoke User")
        create_dialog.get_by_label("Email").fill("browser-smoke@example.in")
        create_dialog.get_by_label("Temporary password").fill("Yojana@123")
        create_dialog.get_by_role("button", name="Create account").click()
        expect(admin_page.get_by_role("dialog", name="Browser Smoke User")).to_be_visible()
        expect(admin_page.get_by_text("No applications yet.")).to_be_visible()
        admin_page.get_by_role("button", name="Close user details").click()

        # Seeded administrator has a currently active login session.
        admin_page.get_by_placeholder(re.compile("Search by name")).fill("admin@yojanamitra.in")
        admin_page.get_by_role("button", name="View").click()
        expect(admin_page.get_by_text("Login and logout sessions")).to_be_visible()
        expect(admin_page.get_by_text("active", exact=True).first).to_be_visible()
        admin_page.get_by_role("button", name="Close user details").click()

        # Mobile chat panel must remain within the viewport.
        mobile = browser.new_context(viewport={"width": 360, "height": 740})
        route_api(mobile)
        mobile_page = mobile.new_page()
        mobile_page.goto(BASE, wait_until="networkidle")
        mobile_page.get_by_role("button", name="Ask YojanaMitra").click()
        dialog = mobile_page.locator("div.fixed.inset-x-3").first
        expect(dialog).to_be_visible()
        box = dialog.bounding_box()
        assert box and box["x"] >= 0 and box["x"] + box["width"] <= 360, box

        browser.close()

    if browser_errors:
        raise AssertionError("Browser errors detected:\n" + "\n".join(browser_errors))


def main() -> None:
    temp_root = Path(tempfile.mkdtemp(prefix="yojanamitra-e2e-"))
    db_path = temp_root / "e2e.db"
    backend_log = (temp_root / "backend.log").open("w+")
    frontend_log = (temp_root / "frontend.log").open("w+")
    env = os.environ.copy()
    env.update({
        "DATABASE_URL": f"sqlite:///{db_path}",
        "RATE_LIMIT_ENABLED": "0",
        "GEMINI_API_KEY": "",
        "API_PROXY_TARGET": f"http://127.0.0.1:{API_PORT}",
    })

    subprocess.run(
        [sys.executable, "-m", "app.seed_data"],
        cwd=BACKEND,
        env=env,
        check=True,
        stdout=subprocess.DEVNULL,
    )
    backend = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(API_PORT)],
        cwd=BACKEND,
        env=env,
        stdout=backend_log,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    frontend: subprocess.Popen | None = None
    try:
        wait_for(f"http://127.0.0.1:{API_PORT}/health")
        try:
            wait_for(BASE, timeout=2)
        except RuntimeError:
            frontend = subprocess.Popen(
                [str(FRONTEND / "node_modules" / ".bin" / "next"), "dev", "-p", str(WEB_PORT)],
                cwd=FRONTEND,
                env=env,
                stdout=frontend_log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            wait_for(BASE, timeout=90)
        run_browser()
        print("PASS: isolated full-stack browser smoke test")
    except Exception:
        backend_log.seek(0)
        frontend_log.seek(0)
        print("\n--- backend log ---\n" + backend_log.read(), file=sys.stderr)
        print("\n--- frontend log ---\n" + frontend_log.read(), file=sys.stderr)
        raise
    finally:
        if frontend is not None:
            stop(frontend)
        stop(backend)
        backend_log.close()
        frontend_log.close()


if __name__ == "__main__":
    main()

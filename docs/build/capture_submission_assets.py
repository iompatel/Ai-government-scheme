#!/usr/bin/env python3
"""Capture current client/admin screens and printable reports on an isolated DB."""

from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import requests
from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
OUT = ROOT / "docs" / "build" / "submission"
SCREENS = OUT / "screenshots"
REPORTS = OUT / "reports"
REPORT_PREVIEWS = OUT / "report-previews"
for folder in (SCREENS, REPORTS, REPORT_PREVIEWS):
    folder.mkdir(parents=True, exist_ok=True)

API_PORT = 8012
WEB_PORT = 3000
BASE = f"http://127.0.0.1:{WEB_PORT}"
API = f"http://127.0.0.1:{API_PORT}/api/v1"
PASSWORD = "Yojana@123"


def wait_for(url: str, timeout: float = 90) -> None:
    deadline = time.time() + timeout
    last_error: Exception | None = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status < 500:
                    return
        except Exception as exc:
            last_error = exc
        time.sleep(0.25)
    raise RuntimeError(f"Timed out waiting for {url}: {last_error}")


def stop(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=8)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def api_login(email: str) -> tuple[dict, dict]:
    response = requests.post(
        f"{API}/auth/login", json={"email": email, "password": PASSWORD}, timeout=10
    )
    response.raise_for_status()
    payload = response.json()
    return payload, {"Authorization": f"Bearer {payload['token']}"}


def prepare_demo_data() -> tuple[dict, dict]:
    # Produce both a completed logout and active sessions for the citizen.
    _, old_citizen_headers = api_login("citizen@yojanamitra.in")
    requests.post(f"{API}/auth/logout", headers=old_citizen_headers, timeout=10).raise_for_status()
    citizen_payload, citizen_headers = api_login("citizen@yojanamitra.in")
    application = requests.post(
        f"{API}/applications",
        headers=citizen_headers,
        json={"scheme_code": "PM-KISAN"},
        timeout=10,
    )
    application.raise_for_status()

    admin_payload, admin_headers = api_login("admin@yojanamitra.in")
    requests.patch(
        f"{API}/admin/applications/{application.json()['application_id']}/status",
        headers=admin_headers,
        json={"status": "documents_ready"},
        timeout=10,
    ).raise_for_status()
    requests.post(
        f"{API}/admin/users",
        headers=admin_headers,
        json={
            "name": "Meera Patel",
            "email": "meera.patel@example.in",
            "password": PASSWORD,
            "role": "citizen",
            "mobile": "+91 98765 40129",
            "state_code": "GJ",
            "preferred_lang": "gu-IN",
        },
        timeout=10,
    ).raise_for_status()
    requests.post(
        f"{API}/admin/notifications",
        headers=admin_headers,
        json={
            "title": "Application update available",
            "body": "Your PM-KISAN documents are ready for the next step. Review the application timeline.",
            "recipient_email": "citizen@yojanamitra.in",
            "scheme_code": "PM-KISAN",
        },
        timeout=10,
    ).raise_for_status()
    return citizen_payload, admin_payload


def save_reports(admin_headers: dict) -> None:
    for report_type in ("schemes", "applications", "users"):
        response = requests.get(
            f"{API}/admin/reports/pdf", params={"type": report_type}, headers=admin_headers, timeout=20
        )
        response.raise_for_status()
        (REPORTS / f"yojanamitra-{report_type}-report.pdf").write_bytes(response.content)

    users = requests.get(f"{API}/admin/users", headers=admin_headers, timeout=10).json()["users"]
    citizen = next(user for user in users if user["email"] == "citizen@yojanamitra.in")
    response = requests.get(
        f"{API}/admin/users/{citizen['user_id']}/report.pdf", headers=admin_headers, timeout=20
    )
    response.raise_for_status()
    (REPORTS / "yojanamitra-user-vikram-chaudhary.pdf").write_bytes(response.content)

    # macOS Quick Look renders a crisp first-page preview without extra packages.
    for pdf in REPORTS.glob("*.pdf"):
        subprocess.run(
            ["qlmanage", "-t", "-s", "1800", "-o", str(REPORT_PREVIEWS), str(pdf)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        generated = REPORT_PREVIEWS / f"{pdf.name}.png"
        destination = REPORT_PREVIEWS / f"{pdf.stem}.png"
        destination.unlink(missing_ok=True)
        generated.rename(destination)


def route_api(context) -> None:
    prefix = f"{BASE}/backend-api/"

    def reroute(route) -> None:
        if route.request.url.startswith(prefix):
            route.continue_(url=f"http://127.0.0.1:{API_PORT}/{route.request.url[len(prefix):]}")
        else:
            route.continue_()

    context.route(f"{BASE}/backend-api/**", reroute)


def login(page, email: str) -> None:
    page.goto(f"{BASE}/login", wait_until="networkidle")
    page.fill("#email", email)
    page.fill("#password", PASSWORD)
    page.locator("form button[type=submit]").click()
    page.wait_for_function("window.localStorage.getItem('ym_token') !== null")
    page.wait_for_load_state("networkidle")


def shot(page, name: str) -> None:
    page.screenshot(path=SCREENS / f"{name}.png", full_page=False)
    print("captured", name)


def capture_browser() -> None:
    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # Public client screens.
        public = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1.5)
        route_api(public)
        page = public.new_page()
        page.set_default_timeout(45_000)
        page.goto(BASE, wait_until="networkidle")
        shot(page, "client-01-home")

        page.fill(
            "#situation",
            "I am a farmer in Gujarat with 3 vigha of land and I do not pay income tax.",
        )
        page.get_by_role("button", name="Continue").click()
        expect(page.locator("#confirm-facts section")).to_be_visible()
        page.locator("#confirm-facts").scroll_into_view_if_needed()
        shot(page, "client-02-readback")
        page.get_by_role("button", name=re.compile("this is correct", re.I)).click()
        expect(page.get_by_text(re.compile("Reference number", re.I))).to_be_visible()
        page.locator("#result").scroll_into_view_if_needed()
        shot(page, "client-03-results")

        page.goto(BASE, wait_until="networkidle")
        page.get_by_role("button", name="Ask YojanaMitra").click()
        expect(page.get_by_placeholder(re.compile("Ask anything"))).to_be_visible()
        shot(page, "client-04-ai-assistant")

        page.goto(f"{BASE}/schemes", wait_until="networkidle")
        shot(page, "client-05-schemes")
        page.goto(f"{BASE}/login", wait_until="networkidle")
        shot(page, "client-06-login")
        page.get_by_role("button", name=re.compile("Create account", re.I)).click()
        shot(page, "client-07-register")

        # Authenticated citizen screens.
        citizen = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1.5)
        route_api(citizen)
        cpage = citizen.new_page()
        cpage.set_default_timeout(45_000)
        login(cpage, "citizen@yojanamitra.in")
        cpage.goto(f"{BASE}/schemes", wait_until="networkidle")
        expect(cpage.get_by_text(re.compile("Your applications", re.I))).to_be_visible()
        shot(cpage, "client-08-my-applications")
        cpage.locator('button[title="Open the application assistant"]').first.click()
        expect(cpage.get_by_text(re.compile("application assistant", re.I)).first).to_be_visible()
        shot(cpage, "client-09-application-assistant")
        cpage.get_by_role("button", name="Close").click()

        # Use a second scheme for the application modal, leaving the seeded app unchanged.
        card = cpage.locator("article", has_text="GJ-SFS").first
        card.get_by_role("button").first.click()
        expect(cpage.get_by_role("dialog")).to_be_visible()
        shot(cpage, "client-10-apply-modal")
        cpage.keyboard.press("Escape")

        cpage.goto(f"{BASE}/profile", wait_until="networkidle")
        shot(cpage, "client-11-profile")
        cpage.get_by_role("button", name="Settings").first.click()
        cpage.get_by_role("menuitem", name=re.compile("Privacy", re.I)).click()
        expect(cpage.get_by_role("dialog")).to_be_visible()
        shot(cpage, "client-12-privacy")
        cpage.keyboard.press("Escape")
        cpage.goto(f"{BASE}/schemes", wait_until="networkidle")
        cpage.get_by_role("button", name=re.compile("Notifications", re.I)).first.click()
        shot(cpage, "client-13-notifications")

        # Administrator screens.
        admin = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1.5)
        route_api(admin)
        apage = admin.new_page()
        apage.set_default_timeout(45_000)
        login(apage, "admin@yojanamitra.in")
        expect(apage.get_by_role("heading", name="Users and activity")).to_be_visible()
        shot(apage, "admin-01-users")
        apage.get_by_role("button", name="Create user").click()
        expect(apage.get_by_role("dialog", name="Create a user")).to_be_visible()
        shot(apage, "admin-02-create-user")
        apage.get_by_role("button", name="Close create user").click()

        apage.get_by_placeholder(re.compile("Search by name")).fill("citizen@yojanamitra.in")
        apage.get_by_role("button", name="View").click()
        expect(apage.get_by_role("dialog", name="Vikram Chaudhary")).to_be_visible()
        shot(apage, "admin-03-user-detail-applications")
        apage.get_by_role("heading", name="Login and logout sessions").scroll_into_view_if_needed()
        shot(apage, "admin-04-user-detail-sessions")
        apage.get_by_role("button", name="Close user details").click()

        for tab, name in (
            ("Schemes", "admin-05-schemes"),
            ("Applications", "admin-06-applications"),
            ("Notifications", "admin-07-notifications"),
            ("Audit", "admin-08-audit"),
            ("Profile", "admin-09-profile"),
        ):
            apage.locator("nav button", has_text=tab).first.click()
            apage.wait_for_timeout(700)
            shot(apage, name)

        browser.close()


def main() -> None:
    temp_root = Path(tempfile.mkdtemp(prefix="yojanamitra-documentation-"))
    backend_log = (temp_root / "backend.log").open("w+")
    frontend_log = (temp_root / "frontend.log").open("w+")
    env = os.environ.copy()
    env.update(
        {
            "DATABASE_URL": f"sqlite:///{temp_root / 'documentation.db'}",
            "RATE_LIMIT_ENABLED": "0",
            "GEMINI_API_KEY": "",
            "API_PROXY_TARGET": f"http://127.0.0.1:{API_PORT}",
        }
    )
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
            wait_for(BASE)

        prepare_demo_data()
        _, admin_headers = api_login("admin@yojanamitra.in")
        save_reports(admin_headers)
        capture_browser()
        print("submission screenshots and reports written to", OUT)
    except Exception:
        backend_log.seek(0)
        frontend_log.seek(0)
        print("\n--- backend log ---\n" + backend_log.read(), file=sys.stderr)
        print("\n--- frontend log ---\n" + frontend_log.read(), file=sys.stderr)
        raise
    finally:
        stop(frontend)
        stop(backend)
        backend_log.close()
        frontend_log.close()


if __name__ == "__main__":
    main()

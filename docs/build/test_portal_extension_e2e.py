#!/usr/bin/env python3
"""End-to-end test of bridge → service worker → official portal content script."""

from __future__ import annotations

import datetime
import http.server
import tempfile
import threading
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
EXTENSION = ROOT / "portal-extension"
YOJANA_URL = "http://127.0.0.1:3000/"


class QuietHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 - BaseHTTPRequestHandler contract
        body = b"<!doctype html><html><body><h1>YojanaMitra extension test</h1></body></html>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass


def ensure_origin():
    try:
        urllib.request.urlopen(YOJANA_URL, timeout=1).close()
        return None
    except Exception:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 3000), QuietHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return server


def main() -> None:
    server = ensure_origin()
    now = datetime.datetime.now(datetime.UTC)
    expires = now + datetime.timedelta(minutes=30)
    plan = {
        "version": 1,
        "application_id": "extension-e2e",
        "scheme_code": "TEST-GOV",
        "scheme_name": "Government Portal Integration Test",
        "official_url": "https://example.gov.in/apply",
        "allowed_host": "example.gov.in",
        "created_at": now.isoformat().replace("+00:00", "Z"),
        "expires_at": expires.isoformat().replace("+00:00", "Z"),
        "fields": [{
            "field_key": "name", "label": "Full name", "value_kind": "text",
            "required": True, "value": "Asha Patel", "display": "Asha Patel",
            "source": "account", "sensitive": False,
        }],
        "safety": {
            "review_required": True, "final_submission_manual": True,
            "otp_manual": True, "captcha_manual": True,
            "esign_manual": True, "document_upload_manual": True,
        },
    }
    portal_html = """
    <!doctype html><html><body><form>
      <label for="name">Full Name *</label><input id="name" required>
      <label for="otp">OTP *</label><input id="otp" required>
      <button type="submit">Submit</button>
    </form></body></html>
    """

    try:
        with tempfile.TemporaryDirectory(prefix="yojanamitra-extension-") as user_data:
            with sync_playwright() as playwright:
                context = playwright.chromium.launch_persistent_context(
                    user_data,
                    channel="chromium",
                    headless=True,
                    args=[
                        f"--disable-extensions-except={EXTENSION}",
                        f"--load-extension={EXTENSION}",
                    ],
                )
                context.route(
                    "https://example.gov.in/**",
                    lambda route: route.fulfill(status=200, content_type="text/html", body=portal_html),
                )
                source = context.new_page()
                source.goto(YOJANA_URL, wait_until="networkidle")
                source.wait_for_function(
                    "document.documentElement.dataset.yojanamitraPortalAssistant === 'ready'"
                )
                with context.expect_page(timeout=10_000) as page_info:
                    source.evaluate(
                        "plan => window.dispatchEvent(new CustomEvent('yojanamitra:start-portal-fill', {detail: JSON.stringify(plan)}))",
                        plan,
                    )
                portal = page_info.value
                portal.wait_for_load_state("domcontentloaded")
                portal.wait_for_selector("#ym-portal-assistant-host")
                assert portal.url == "https://example.gov.in/apply"
                assert portal.input_value("#name") == "Asha Patel"
                assert portal.input_value("#otp") == ""
                context.close()
    finally:
        if server:
            server.shutdown()
            server.server_close()
    print("PASS: full portal extension opens the verified tab, fills drafts, and leaves OTP manual")


if __name__ == "__main__":
    main()

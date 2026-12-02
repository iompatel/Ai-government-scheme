"""Captures every screen of YojanaMitra with Playwright, for the project documentation PDF.

Run with the backend on :8000 and the frontend on :3000:
    ./venv/bin/python3 ../docs/build/take_screenshots.py
"""
import os
import re
from playwright.sync_api import sync_playwright, expect

BASE = os.environ.get("YM_BASE", "http://localhost:3000")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screenshots")
os.makedirs(OUT, exist_ok=True)

CITIZEN = ("citizen@yojanamitra.in", "Yojana@123")
ADMIN = ("admin@yojanamitra.in", "Yojana@123")
FARMER_GJ = "I am a farmer in Gujarat with 3 vigha of land and I do not pay income tax."
FARMER_RJ = "I am a farmer in Rajasthan with 3 bigha of land."


def shot(page, name):
    page.screenshot(path=os.path.join(OUT, f"{name}.png"))
    print("shot", name)


def fill_and_continue(page, text):
    page.locator("textarea").first.fill(text)
    page.get_by_role("button", name=re.compile("Continue", re.I)).click()


def open_settings(page):
    page.get_by_role("button", name="Settings").first.click()


def login(page, email, password):
    page.goto(f"{BASE}/login", wait_until="networkidle")
    page.fill("#email", email)
    page.fill("#password", password)
    page.locator("form button[type=submit]").click()
    page.wait_for_load_state("networkidle")


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ── Context A: anonymous visitor → citizen ──────────────────────────
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
        page = ctx.new_page()
        page.set_default_timeout(45000)

        # 1. Home hero
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(800)
        shot(page, "01_home")

        # 2. Typed input → read-back gate
        fill_and_continue(page, FARMER_GJ)
        expect(page.locator("#confirm-facts section").first).to_be_visible()
        page.locator("#confirm-facts").scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        shot(page, "02_readback")

        # 3. Results
        page.get_by_role("button", name=re.compile("this is correct", re.I)).click()
        expect(page.locator("#result > *").first).to_be_visible(timeout=30000)
        page.locator("#result").scroll_into_view_if_needed()
        page.wait_for_timeout(500)
        shot(page, "03_results")

        # 4. Rule trace expanded
        page.get_by_text("How was this decided?").first.click()
        page.wait_for_timeout(500)
        shot(page, "04_rule_trace")

        # 5. Ambiguity modal (Rajasthan bigha)
        page.goto(BASE, wait_until="networkidle")
        fill_and_continue(page, FARMER_RJ)
        expect(page.get_by_role("dialog")).to_be_visible()
        page.wait_for_timeout(400)
        shot(page, "05_ambiguity")
        page.get_by_role("dialog").get_by_role("button").last.click()  # pick a variant to dismiss

        # 6. Public catalogue
        page.goto(f"{BASE}/schemes", wait_until="networkidle")
        page.wait_for_timeout(500)
        shot(page, "06_schemes")

        # 7. State filter (Bihar)
        page.get_by_role("combobox").first.select_option(label="Bihar")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(500)
        shot(page, "07_schemes_state_filter")

        # 8/9. Login + register
        page.goto(f"{BASE}/login", wait_until="networkidle")
        shot(page, "08_login")
        page.get_by_role("button", name=re.compile("Create account", re.I)).click()
        page.wait_for_timeout(300)
        shot(page, "09_register")

        # 10. Chat greeting (citizen, named)
        login(page, *CITIZEN)
        page.wait_for_timeout(800)
        page.get_by_role("button", name=re.compile("Ask YojanaMitra")).click()
        expect(page.get_by_text(re.compile("I am YojanaMitra|YojanaMitra, your guide", re.I)).first).to_be_visible()
        page.wait_for_timeout(400)
        shot(page, "10_chat_greeting")
        page.get_by_role("button", name="Close assistant").click()

        # 11. Apply modal
        page.goto(f"{BASE}/schemes", wait_until="networkidle")
        page.locator("article", has_text="PM-KISAN").first.get_by_role("button").first.click()
        expect(page.get_by_role("dialog")).to_be_visible()
        page.wait_for_timeout(400)
        shot(page, "11_apply_modal")
        page.get_by_role("button", name=re.compile("Apply on the official portal", re.I)).click()
        # The modal hands over to the department's real portal in this tab — come back.
        page.wait_for_timeout(1500)
        page.goto(f"{BASE}/schemes", wait_until="networkidle")
        expect(page.get_by_text(re.compile("Your applications", re.I))).to_be_visible()
        page.wait_for_timeout(600)
        shot(page, "12_schemes_your_applications")

        # 13. Application assistant with greeting
        page.locator('button[title="Open the application assistant"]').first.click()
        expect(page.get_by_text(re.compile("application assistant", re.I)).first).to_be_visible()
        page.wait_for_timeout(500)
        shot(page, "13_application_assistant")
        page.get_by_role("button", name="Close").click()

        # 14. Profile
        page.goto(f"{BASE}/profile", wait_until="networkidle")
        page.wait_for_timeout(400)
        shot(page, "14_profile")

        # 15. Privacy / DPDP modal
        open_settings(page)
        page.get_by_role("menuitem", name=re.compile("Privacy", re.I)).click()
        expect(page.get_by_role("dialog")).to_be_visible()
        page.wait_for_timeout(400)
        shot(page, "15_privacy")
        page.keyboard.press("Escape")

        # 16. Hindi home
        page.goto(BASE, wait_until="networkidle")
        open_settings(page)
        page.get_by_role("menuitem", name="हिन्दी").click()
        page.wait_for_timeout(700)
        shot(page, "16_home_hindi")

        # switch back to English (menu stays open after a language switch)
        if not page.get_by_role("menuitem", name="English").is_visible():
            open_settings(page)
        page.get_by_role("menuitem", name="English").click()
        page.wait_for_timeout(500)

        # ── Context B: administrator ─────────────────────────────────────────
        admin_ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
        apage = admin_ctx.new_page()
        apage.set_default_timeout(45000)

        # 17. Admin lands straight on the panel (Schemes tab)
        login(apage, *ADMIN)
        apage.wait_for_url(f"{BASE}/admin", timeout=30000)
        apage.wait_for_timeout(1000)
        shot(apage, "17_admin_schemes")

        # 18. Applications tab + status change (notifies the citizen)
        apage.locator("nav button", has_text="Applications").first.click()
        apage.wait_for_timeout(800)
        shot(apage, "18_admin_applications")
        sel = apage.locator("tbody select").first
        if sel.count():
            sel.select_option("documents_ready")
            apage.wait_for_timeout(800)

        # 19. Notifications tab + broadcast
        apage.locator("nav button", has_text="Notifications").first.click()
        apage.wait_for_timeout(500)
        apage.locator("input").first.fill("New scheme announced for farmers")
        apage.locator("textarea").first.fill(
            "The new agriculture support scheme is now open for applications. Check your eligibility today."
        )
        apage.get_by_role("button", name=re.compile("Send notification", re.I)).click()
        expect(apage.get_by_text(re.compile("Delivered to", re.I))).to_be_visible()
        apage.wait_for_timeout(500)
        shot(apage, "19_admin_notifications")

        # 20/21. Audit + Profile tabs
        apage.locator("nav button", has_text="Audit").first.click()
        apage.wait_for_timeout(500)
        shot(apage, "20_admin_audit")
        apage.locator("nav button", has_text="Profile").first.click()
        apage.wait_for_timeout(500)
        shot(apage, "21_admin_profile")

        # 22. Citizen's bell now has notifications
        page.bring_to_front()
        page.goto(f"{BASE}/schemes", wait_until="networkidle")
        page.get_by_role("button", name=re.compile("Notifications", re.I)).first.click()
        page.wait_for_timeout(500)
        shot(page, "22_notifications_bell")

        browser.close()
    print("done →", OUT)


if __name__ == "__main__":
    main()

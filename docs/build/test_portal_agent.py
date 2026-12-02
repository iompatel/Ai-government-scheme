#!/usr/bin/env python3
"""Browser-level contract test for the supervised government-portal filler."""

from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "portal-extension" / "portal-agent.js"


PLAN = {
    "version": 1,
    "application_id": "test-application",
    "scheme_code": "TEST-GOV",
    "scheme_name": "Test Government Scheme",
    "official_url": "https://example.gov.in/apply",
    "allowed_host": "example.gov.in",
    "expires_at": "2099-01-01T00:00:00Z",
    "fields": [
        {"field_key": "name", "label": "Full name", "value_kind": "text", "value": "Asha Patel", "display": "Asha Patel"},
        {"field_key": "email", "label": "Email address", "value_kind": "text", "value": "asha@example.in", "display": "asha@example.in"},
        {"field_key": "mobile", "label": "Mobile number", "value_kind": "text", "value": "+91 98765 43210", "display": "+91 98765 43210"},
        {"field_key": "state_code", "label": "State", "value_kind": "select", "value": "GJ", "display": "Gujarat"},
        {"field_key": "date_of_birth", "label": "Date of birth", "value_kind": "date", "value": "1995-08-15", "display": "1995-08-15"},
        {"field_key": "gender", "label": "Gender", "value_kind": "select", "value": "female", "display": "Female"},
        {"field_key": "annual_income", "label": "Annual family income", "value_kind": "number", "value": 250000, "display": "₹250,000"},
    ],
}


FORM = """
<!doctype html><html><body>
  <form id="government-form">
    <label for="full-name">Full Name *</label><input id="full-name" name="applicantName" required>
    <label for="email">Email Address *</label><input id="email" type="email" required>
    <label for="phone">मोबाइल नंबर *</label><input id="phone" type="tel" required>
    <label for="state">રાજ્ય *</label><select id="state" required><option value="">Choose</option><option value="GJ">Gujarat</option><option value="RJ">Rajasthan</option></select>
    <label for="dob">Date of Birth *</label><input id="dob" type="date" required>
    <fieldset><legend>Gender *</legend><label><input type="radio" name="gender" value="male" required> Male</label><label><input type="radio" name="gender" value="female" required> Female</label></fieldset>
    <label for="income">Annual Household Income *</label><input id="income" type="number" required>
    <label for="village">Village Name *</label><input id="village" required>
    <label for="otp">OTP *</label><input id="otp" inputmode="numeric" required>
    <button id="submit" type="submit">Submit application</button>
  </form>
  <script>window.submitCount=0;document.querySelector('form').addEventListener('submit',e=>{e.preventDefault();window.submitCount+=1})</script>
</body></html>
"""


def main() -> None:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.set_content(FORM)
        page.evaluate(
            """plan => {
              window.__portalMessages=[];
              window.chrome={runtime:{lastError:null,sendMessage:(message,callback)=>{
                window.__portalMessages.push(message);
                if(message.type==='YM_GET_PORTAL_PLAN' && callback) callback({ok:true,plan});
                else if(callback) callback({ok:true});
              }}};
            }""",
            PLAN,
        )
        page.add_script_tag(path=SCRIPT)
        page.wait_for_selector("#ym-portal-assistant-host")

        assert page.input_value("#full-name") == "Asha Patel"
        assert page.input_value("#email") == "asha@example.in"
        assert page.input_value("#phone") == "+91 98765 43210"
        assert page.input_value("#state") == "GJ"
        assert page.input_value("#dob") == "1995-08-15"
        assert page.locator('input[name="gender"][value="female"]').is_checked()
        assert page.input_value("#income") == "250000"
        assert page.evaluate("window.submitCount") == 0

        summary = page.locator("#ym-portal-assistant-host").evaluate(
            "host => host.shadowRoot.textContent"
        )
        assert "Village Name".lower() in summary.lower()
        assert "OTP".lower() in summary.lower()
        assert "final Submit".lower() in summary.lower()

        # A portal-only required field can be supplied by the citizen in the
        # overlay; identity challenges remain manual.
        page.locator("#ym-portal-assistant-host").evaluate(
            """host => {
              const input=host.shadowRoot.querySelector('.ym-answer');
              input.value='Navagam';
              input.dispatchEvent(new Event('input',{bubbles:true}));
              input.parentElement.querySelector('.ym-small-button').click();
            }"""
        )
        page.wait_for_function("document.querySelector('#village').value === 'Navagam'")
        assert page.input_value("#otp") == ""
        assert page.evaluate("window.submitCount") == 0
        browser.close()
    print("PASS: portal agent fills known fields, asks for unknowns, and never submits")


if __name__ == "__main__":
    main()

import os
# Tests run against their own database file so the live dev server (port 8001)
# never blocks or pollutes them. Must be set before app imports.
# Rate limiting is disabled in tests: suites make many rapid calls by design;
# live 429 behaviour is verified separately against the running server.
_TEST_DB = "./yojanamitra-test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB}"
os.environ["RATE_LIMIT_ENABLED"] = "0"
# Keep extraction tests deterministic even when the developer has exported a key.
os.environ["GEMINI_API_KEY"] = ""
if os.path.exists(_TEST_DB):
    os.remove(_TEST_DB)

import uuid
import unittest
from fastapi.testclient import TestClient
from app.main import app
from app.db import init_db
from app.seed_data import seed_all

init_db()
seed_all()

class TestYojanaMitraAPI(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    # Seeded officer account (see docs): only this exists for the staff role
    SEEDED_OFFICER_EMAILS = {"admin": "admin@yojanamitra.in"}

    def _make_staff_account(self, role="admin"):
        """Signs in with the seeded officer account and returns (headers, email).
        Officer accounts are provisioned by the department, so registration
        cannot create them."""
        email = self.SEEDED_OFFICER_EMAILS[role]
        l_res = self.client.post("/api/v1/auth/login", json={
            "email": email, "password": "Yojana@123"
        })
        self.assertEqual(l_res.status_code, 200, f"staff login failed: {l_res.text}")
        token = l_res.json()["token"]
        return {"Authorization": f"Bearer {token}"}, email

    def test_health(self):
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["engine_version"], "3.0.0")
        self.assertFalse(res.json()["ai"]["configured"])
        self.assertEqual(res.json()["ai"]["fallback"], "deterministic")
        self.assertEqual(res.json()["database"], "ok")
        self.assertEqual(res.headers["x-content-type-options"], "nosniff")
        self.assertEqual(res.headers["x-frame-options"], "DENY")
        self.assertEqual(res.headers["cache-control"], "no-store")

    def test_admin_pdf_reports(self):
        admin_headers, _ = self._make_staff_account("admin")
        for report_type in ("schemes", "applications", "users"):
            response = self.client.get(
                f"/api/v1/admin/reports/pdf?type={report_type}", headers=admin_headers
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["content-type"], "application/pdf")
            self.assertTrue(response.content.startswith(b"%PDF"))
        denied = self.client.get("/api/v1/admin/reports/pdf?type=schemes")
        self.assertEqual(denied.status_code, 401)

    def test_land_variant_clarification_contract(self):
        response = self.client.post("/api/v1/screening/clarify", json={
            "fact_key": "land_holding", "variant": "kachcha",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["variant"], "kachcha")
        invalid = self.client.post("/api/v1/screening/clarify", json={
            "fact_key": "land_holding", "variant": "guessed",
        })
        self.assertEqual(invalid.status_code, 422)

    def test_register_login_me_logout(self):
        # 1. Register
        email = f"citizen-{uuid.uuid4().hex[:8]}@example.in"
        r_res = self.client.post("/api/v1/auth/register", json={
            "name": "Test Citizen",
            "email": email,
            "password": "Yojana@123",
        })
        self.assertEqual(r_res.status_code, 200)
        self.assertEqual(r_res.json()["user"]["role"], "citizen")

        # 2. Duplicate email is rejected
        dup_res = self.client.post("/api/v1/auth/register", json={
            "name": "Test Citizen", "email": email, "password": "Yojana@123"
        })
        self.assertEqual(dup_res.status_code, 409)

        # 3. Login
        l_res = self.client.post("/api/v1/auth/login", json={
            "email": email, "password": "Yojana@123"
        })
        if l_res.status_code != 200:
            from app.db import get_connection
            _c = get_connection()
            print("DEBUG accounts:", [dict(r) for r in _c.execute("SELECT email_norm, role, substr(password_hash,1,25) AS ph FROM citizen").fetchall()])
            _c.close()
        self.assertEqual(l_res.status_code, 200, f"staff login failed: {l_res.text}")
        token = l_res.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 4. Me
        me_res = self.client.get("/api/v1/auth/me", headers=headers)
        self.assertEqual(me_res.status_code, 200)
        self.assertEqual(me_res.json()["email"], email)

        # A caller cannot attach a screening decision to an account merely by
        # knowing its ID; the bearer session must identify the same citizen.
        named_payload = {
            "citizen_id": r_res.json()["user"]["user_id"],
            "confirmed_facts": {"occupation": {"value": "student", "confirmed": True}},
        }
        unauth_named = self.client.post("/api/v1/screening/decide", json=named_payload)
        self.assertEqual(unauth_named.status_code, 401)
        auth_named = self.client.post("/api/v1/screening/decide", json=named_payload, headers=headers)
        self.assertEqual(auth_named.status_code, 200)

        # 5. Wrong password rejected
        bad_res = self.client.post("/api/v1/auth/login", json={
            "email": email, "password": "wrong-password"
        })
        self.assertEqual(bad_res.status_code, 401)

        # 6. Logout, then me() fails
        lo_res = self.client.post("/api/v1/auth/logout", headers=headers)
        self.assertEqual(lo_res.status_code, 200)
        me_after = self.client.get("/api/v1/auth/me", headers=headers)
        self.assertEqual(me_after.status_code, 401)

    def test_auth_rate_limit_is_scoped_to_credential_checks(self):
        """Normal /auth/me traffic must never consume the sign-in bucket."""
        from app import main, ratelimit

        old_enabled = ratelimit.RATE_LIMIT_ENABLED
        old_auth_limit = main.RATE_LIMIT_AUTH_PER_MIN
        old_api_limit = main.RATE_LIMIT_API_PER_MIN
        ratelimit.RATE_LIMIT_ENABLED = True
        main.RATE_LIMIT_AUTH_PER_MIN = 2
        main.RATE_LIMIT_API_PER_MIN = 100
        ip_headers = {"X-Forwarded-For": "198.51.100.77"}
        try:
            first = self.client.post("/api/v1/auth/login", headers=ip_headers, json={
                "email": "citizen@yojanamitra.in", "password": "Yojana@123",
            })
            self.assertEqual(first.status_code, 200, first.text)
            token = first.json()["token"]
            session_headers = {**ip_headers, "Authorization": f"Bearer {token}"}
            for _ in range(6):
                me_res = self.client.get("/api/v1/auth/me", headers=session_headers)
                self.assertEqual(me_res.status_code, 200, me_res.text)

            second = self.client.post("/api/v1/auth/login", headers=ip_headers, json={
                "email": "citizen@yojanamitra.in", "password": "Yojana@123",
            })
            self.assertEqual(second.status_code, 200, second.text)
            third = self.client.post("/api/v1/auth/login", headers=ip_headers, json={
                "email": "citizen@yojanamitra.in", "password": "Yojana@123",
            })
            self.assertEqual(third.status_code, 429)
            self.assertIn("Retry-After", third.headers)
            self.assertIn("Too many sign-in attempts", third.json()["detail"])
        finally:
            ratelimit.RATE_LIMIT_ENABLED = old_enabled
            main.RATE_LIMIT_AUTH_PER_MIN = old_auth_limit
            main.RATE_LIMIT_API_PER_MIN = old_api_limit

    def test_deactivated_account_login_and_profile_mobile_clear(self):
        email = f"deactivation-{uuid.uuid4().hex[:8]}@example.in"
        registered = self.client.post("/api/v1/auth/register", json={
            "name": "Deactivation Test", "email": email,
            "password": "Yojana@123", "mobile": "9876543210",
        })
        self.assertEqual(registered.status_code, 200, registered.text)
        user_id = registered.json()["user"]["user_id"]
        user_headers = {"Authorization": f"Bearer {registered.json()['token']}"}

        cleared = self.client.patch("/api/v1/auth/profile", json={"mobile": ""}, headers=user_headers)
        self.assertEqual(cleared.status_code, 200, cleared.text)
        self.assertIsNone(cleared.json()["mobile"])

        admin_headers, _ = self._make_staff_account("admin")
        off = self.client.patch(
            f"/api/v1/admin/users/{user_id}", json={"active": False}, headers=admin_headers,
        )
        self.assertEqual(off.status_code, 200, off.text)
        blocked = self.client.post("/api/v1/auth/login", json={
            "email": email, "password": "Yojana@123",
        })
        self.assertEqual(blocked.status_code, 403)
        self.assertIn("deactivated", blocked.json()["detail"].lower())

        on = self.client.patch(
            f"/api/v1/admin/users/{user_id}", json={"active": True}, headers=admin_headers,
        )
        self.assertEqual(on.status_code, 200, on.text)
        restored = self.client.post("/api/v1/auth/login", json={
            "email": email, "password": "Yojana@123",
        })
        self.assertEqual(restored.status_code, 200, restored.text)

    def test_replay_requires_staff_role(self):
        # An anonymous caller is rejected outright.
        d_res = self.client.post("/api/v1/screening/decide", json={
            "confirmed_facts": {
                "occupation": {"value": "farmer", "confirmed": True},
                "state_code": {"value": "GJ", "confirmed": True},
                "is_income_tax_payer": {"value": False, "confirmed": True}
            }
        })
        self.assertEqual(d_res.status_code, 200)
        ref = d_res.json()["reference"]

        no_auth = self.client.post(f"/api/v1/admin/decisions/{ref}/replay", json={
            "reference": ref, "mode": "as_decided"
        })
        self.assertEqual(no_auth.status_code, 401)

        # A citizen account is allowed to exist but not to replay.
        email = f"citizen-{uuid.uuid4().hex[:8]}@example.in"
        c_res = self.client.post("/api/v1/auth/register", json={
            "name": "Plain Citizen", "email": email, "password": "Yojana@123"
        })
        citizen_headers = {"Authorization": f"Bearer {c_res.json()['token']}"}
        forbidden = self.client.post(f"/api/v1/admin/decisions/{ref}/replay",
                                     json={"reference": ref, "mode": "as_decided"},
                                     headers=citizen_headers)
        self.assertEqual(forbidden.status_code, 403)

        # Staff can replay, and it matches bit for bit.
        staff_headers, _ = self._make_staff_account("admin")
        ok_res = self.client.post(f"/api/v1/admin/decisions/{ref}/replay",
                                  json={"reference": ref, "mode": "as_decided"},
                                  headers=staff_headers)
        self.assertEqual(ok_res.status_code, 200)
        self.assertTrue(ok_res.json()["matches_original"])

    def test_scheme_application_flow(self):
        # Register a citizen with profile details
        email = f"apply-{uuid.uuid4().hex[:8]}@example.in"
        mobile = "+91 98" + str(uuid.uuid4().int)[:8]
        r_res = self.client.post("/api/v1/auth/register", json={
            "name": "Apply Test", "email": email, "password": "Yojana@123",
            "mobile": mobile, "gender": "female"
        })
        self.assertEqual(r_res.status_code, 200)
        self.assertEqual(r_res.json()["user"]["gender"], "female")
        citizen_headers = {"Authorization": f"Bearer {r_res.json()['token']}"}

        # Applying without signing in is rejected
        anon_res = self.client.post("/api/v1/applications", json={"scheme_code": "PM-KISAN"})
        self.assertEqual(anon_res.status_code, 401)

        # Apply succeeds
        apply_res = self.client.post("/api/v1/applications", json={"scheme_code": "PM-KISAN"},
                                     headers=citizen_headers)
        self.assertEqual(apply_res.status_code, 200)
        self.assertEqual(apply_res.json()["status"], "started")

        # Applying twice to the same scheme is rejected
        dup_res = self.client.post("/api/v1/applications", json={"scheme_code": "PM-KISAN"},
                                   headers=citizen_headers)
        self.assertEqual(dup_res.status_code, 409)

        # Unknown scheme is rejected
        missing_res = self.client.post("/api/v1/applications", json={"scheme_code": "NOPE"},
                                       headers=citizen_headers)
        self.assertEqual(missing_res.status_code, 404)

        # Citizens cannot list everyone's applications
        forbidden = self.client.get("/api/v1/admin/applications", headers=citizen_headers)
        self.assertEqual(forbidden.status_code, 403)

        # Staff can see the applicant's details, and the admin can change the status
        staff_headers, _ = self._make_staff_account("admin")
        list_res = self.client.get("/api/v1/admin/applications", headers=staff_headers)
        self.assertEqual(list_res.status_code, 200)
        mine = next((a for a in list_res.json()["applications"] if a["applicant_email"] == email), None)
        self.assertIsNotNone(mine)
        self.assertEqual(mine["applicant_mobile"], mobile)
        self.assertEqual(mine["applicant_gender"], "female")

        admin_headers, _ = self._make_staff_account("admin")
        upd_res = self.client.patch(
            f"/api/v1/admin/applications/{mine['application_id']}/status",
            json={"status": "submitted"}, headers=admin_headers)
        self.assertEqual(upd_res.status_code, 200)

        # The citizen sees their own application with the new status
        mine_res = self.client.get("/api/v1/applications/mine", headers=citizen_headers)
        self.assertEqual(mine_res.status_code, 200)
        self.assertEqual(mine_res.json()["applications"][0]["status"], "submitted")

    def test_field_answer_parsing_any_language(self):
        """The heuristic parser must understand replies in Hindi, Gujarati and English."""
        from app.extractor import parse_field_answer

        # Income in Hindi with lakh conversion
        r = parse_field_answer("number", "Annual family income (₹)", "मेरी सालाना आय 2 लाख रुपये है")
        self.assertEqual(r["value"], 200000)

        # Income in Gujarati
        r = parse_field_answer("number", "Annual family income (₹)", "મારી આવક 3 લાખ છે")
        self.assertEqual(r["value"], 300000)

        # Yes/no in Hindi
        r = parse_field_answer("bool", "Do you pay income tax?", "नहीं")
        self.assertIs(r["value"], False)
        r = parse_field_answer("bool", "Do you pay income tax?", "हाँ")
        self.assertIs(r["value"], True)

        # Category in Gujarati
        r = parse_field_answer("select", "Social category", "અનુસૂચિત જાતિ", options=["GEN", "OBC", "SC", "ST", "EWS"])
        self.assertEqual(r["value"], "SC")

        # Occupation in Hindi
        r = parse_field_answer("select", "Occupation", "मैं किसान हूँ", options=["farmer", "student", "labourer"])
        self.assertEqual(r["value"], "farmer")

        # State in Gujarati script
        r = parse_field_answer("select", "State", "ગુજરાત", options=["GJ", "RJ", "MH"])
        self.assertEqual(r["value"], "GJ")

        # Date
        r = parse_field_answer("date", "Date of birth", "15/08/1990")
        self.assertEqual(r["value"], "1990-08-15")

        # Land with unit
        r = parse_field_answer("land", "Land holding", "3 बीघा जमीन")
        self.assertEqual(r["value"]["number"], 3.0)
        self.assertEqual(r["value"]["unit_code"], "bigha")

        # Unanswerable raises
        with self.assertRaises(ValueError):
            parse_field_answer("bool", "Do you pay income tax?", "मेरा नाम राम है")

        # Calendar-invalid dates must not silently enter an application.
        with self.assertRaises(ValueError):
            parse_field_answer("date", "Date of birth", "31/02/2002")

    def test_offline_extractor_avoids_harmful_substring_guesses(self):
        """Offline extraction must prefer missing data over a wrong fact."""
        from app.extractor import _extract_heuristic

        student = _extract_heuristic("I am a student in Gujarat", "en-IN")
        self.assertEqual(student["occupation"], "student")
        self.assertIsNone(student["social_category"])  # "student" is not ST

        school = _extract_heuristic("I study in school in Uttar Pradesh", "en-IN")
        self.assertEqual(school["occupation"], "student")
        self.assertEqual(school["state_code"], "UP")
        self.assertIsNone(school["social_category"])  # "school" is not SC

        common_words = _extract_heuristic("I work as a farmer and grew up in a village", "en-IN")
        self.assertIsNone(common_words["state_code"])  # "as" is not Assam; "up" is not UP

        english_tax = _extract_heuristic(
            "I am not an income tax payer and I am a farmer in Gujarat", "en-IN"
        )
        self.assertIs(english_tax["is_income_tax_payer"], False)

        hindi_tax = _extract_heuristic(
            "मैं राजस्थान का किसान हूँ और आयकर नहीं भरता", "hi-IN"
        )
        self.assertEqual(hindi_tax["state_code"], "RJ")
        self.assertIs(hindi_tax["is_income_tax_payer"], False)

        gujarati_tax = _extract_heuristic(
            "હું ગુજરાતનો ખેડૂત છું, મારી પાસે ૩ વીઘા જમીન છે અને ટેક્સ ભરતો નથી",
            "gu-IN",
        )
        self.assertEqual(gujarati_tax["land_holding"], 3.0)
        self.assertIs(gujarati_tax["is_income_tax_payer"], False)

    def test_ai_application_assistant_flow(self):
        """Apply → form asks for missing fields → answers in any language → complete → mark submitted."""
        email = f"assist-{uuid.uuid4().hex[:8]}@example.in"
        mobile = "+91 90" + str(uuid.uuid4().int)[:8]
        r_res = self.client.post("/api/v1/auth/register", json={
            "name": "Assistant Test", "email": email, "password": "Yojana@123",
            "mobile": mobile, "gender": "male"
        })
        headers = {"Authorization": f"Bearer {r_res.json()['token']}"}

        app_res = self.client.post("/api/v1/applications", json={"scheme_code": "MYSY-GJ"}, headers=headers)
        self.assertEqual(app_res.status_code, 200)
        application_id = app_res.json()["application_id"]

        # Form state: profile fields prefilled, fact fields missing
        form_res = self.client.get(f"/api/v1/applications/{application_id}/form", headers=headers)
        self.assertEqual(form_res.status_code, 200)
        form = form_res.json()
        self.assertFalse(form["completed"])
        self.assertGreater(form["required_total"], form["required_filled"])
        by_key = {f["field_key"]: f for f in form["fields"]}
        self.assertEqual(by_key["name"]["state"], "from_account")
        self.assertEqual(by_key["mobile"]["state"], "from_account")
        self.assertEqual(by_key["gender"]["state"], "from_account")
        self.assertEqual(by_key["annual_income"]["state"], "missing")
        self.assertIn("ai_message", form)
        self.assertTrue(form["watch_note"])

        # Another citizen must not read this form
        other_res = self.client.post("/api/v1/auth/register", json={
            "name": "Other", "email": f"other-{uuid.uuid4().hex[:6]}@example.in",
            "password": "Yojana@123"})
        other_headers = {"Authorization": f"Bearer {other_res.json()['token']}"}
        forbidden = self.client.get(f"/api/v1/applications/{application_id}/form", headers=other_headers)
        self.assertEqual(forbidden.status_code, 403)

        # Staff can read it, but cannot answer on the citizen's behalf
        staff_headers, _ = self._make_staff_account("admin")
        staff_view = self.client.get(f"/api/v1/applications/{application_id}/form", headers=staff_headers)
        self.assertEqual(staff_view.status_code, 200)
        staff_answer = self.client.post(f"/api/v1/applications/{application_id}/answers",
                                        json={"field_key": "annual_income", "raw_answer": "100000"},
                                        headers=staff_headers)
        self.assertEqual(staff_answer.status_code, 403)

        # Answer in Hindi → parsed to 250000
        a1 = self.client.post(f"/api/v1/applications/{application_id}/answers",
                              json={"field_key": "annual_income", "raw_answer": "मेरी सालाना आय 2.5 लाख है", "lang": "hi-IN"},
                              headers=headers)
        self.assertEqual(a1.status_code, 200)
        form1 = a1.json()
        self.assertNotIn("Annual family income (₹)", form1["missing_labels"])
        self.assertFalse(form1["completed"])

        # Answer in Gujarati for occupation
        a2 = self.client.post(f"/api/v1/applications/{application_id}/answers",
                              json={"field_key": "occupation", "raw_answer": "હું વિદ્યાર્થી છું", "lang": "gu-IN"},
                              headers=headers)
        self.assertEqual(a2.status_code, 200)

        # State in Hindi
        a3 = self.client.post(f"/api/v1/applications/{application_id}/answers",
                              json={"field_key": "state_code", "raw_answer": "गुजरात", "lang": "hi-IN"},
                              headers=headers)
        self.assertEqual(a3.status_code, 200)
        by_key = {f["field_key"]: f for f in a3.json()["fields"]}
        self.assertEqual(by_key["state_code"]["display"], "GJ")

        # A nonsense answer to a field is rejected with a helpful message
        bad = self.client.post(f"/api/v1/applications/{application_id}/answers",
                               json={"field_key": "date_of_birth", "raw_answer": "मुझे नहीं पता क्या बोलूँ", "lang": "hi-IN"},
                               headers=headers)
        self.assertEqual(bad.status_code, 422)

        # Complete the rest: DOB + social category
        a4 = self.client.post(f"/api/v1/applications/{application_id}/answers",
                              json={"field_key": "date_of_birth", "raw_answer": "01-01-2002", "lang": "hi-IN"},
                              headers=headers)
        a5 = self.client.post(f"/api/v1/applications/{application_id}/answers",
                              json={"field_key": "social_category", "raw_answer": "OBC", "lang": "en-IN"},
                              headers=headers)
        final = a5.json()
        self.assertTrue(final["completed"])
        self.assertEqual(final["required_filled"], final["required_total"])
        self.assertIn("official portal", final["ai_message"].lower())

        # Events logged: created + 5 answers + form_completed
        kinds = [e["kind"] for e in final["events"]]
        self.assertIn("form_completed", kinds)
        self.assertIn("application_created", kinds)

        # Supervised portal filling requires explicit consent, remains owner-only,
        # and exposes only collected form values for a verified government host.
        no_consent = self.client.post(
            f"/api/v1/applications/{application_id}/portal-plan",
            json={"consent": False}, headers=headers,
        )
        self.assertEqual(no_consent.status_code, 422)
        other_plan = self.client.post(
            f"/api/v1/applications/{application_id}/portal-plan",
            json={"consent": True}, headers=other_headers,
        )
        self.assertEqual(other_plan.status_code, 403)
        plan_res = self.client.post(
            f"/api/v1/applications/{application_id}/portal-plan",
            json={"consent": True}, headers=headers,
        )
        self.assertEqual(plan_res.status_code, 200, plan_res.text)
        plan = plan_res.json()
        self.assertEqual(plan["version"], 1)
        self.assertEqual(plan["allowed_host"], "mysy.guj.nic.in")
        self.assertTrue(plan["official_url"].startswith("https://"))
        self.assertTrue(plan["safety"]["final_submission_manual"])
        self.assertTrue(plan["safety"]["captcha_manual"])
        plan_fields = {field["field_key"]: field for field in plan["fields"]}
        self.assertEqual(plan_fields["annual_income"]["value"], 250000)
        self.assertEqual(plan_fields["name"]["source"], "account")
        self.assertIn("email", plan_fields)
        self.assertNotIn("password", str(plan).lower())
        self.assertNotIn("token", str(plan).lower())

        # Citizen marks it submitted → watch message switches to department tracking
        sub_res = self.client.post(f"/api/v1/applications/{application_id}/mark-submitted", headers=headers)
        self.assertEqual(sub_res.status_code, 200)
        self.assertEqual(sub_res.json()["status"], "submitted")
        self.assertIn("watching", sub_res.json()["ai_message"].lower())

        # Cannot mark twice
        again = self.client.post(f"/api/v1/applications/{application_id}/mark-submitted", headers=headers)
        self.assertEqual(again.status_code, 409)

        after_submission = self.client.post(
            f"/api/v1/applications/{application_id}/portal-plan",
            json={"consent": True}, headers=headers,
        )
        self.assertEqual(after_submission.status_code, 409)

    def test_portal_url_allowlist(self):
        from app.main import _is_allowed_government_portal

        self.assertTrue(_is_allowed_government_portal("https://pmkisan.gov.in"))
        self.assertTrue(_is_allowed_government_portal("https://mysy.guj.nic.in/path"))
        self.assertFalse(_is_allowed_government_portal("http://pmkisan.gov.in"))
        self.assertFalse(_is_allowed_government_portal("https://gov.in.evil.example/form"))
        self.assertFalse(_is_allowed_government_portal("https://example.com/gov.in"))
        self.assertFalse(_is_allowed_government_portal("https://user:pass@pmkisan.gov.in"))
        self.assertFalse(_is_allowed_government_portal("https://pmkisan.gov.in:8443"))

    def test_profile_update(self):
        email = f"prof-{uuid.uuid4().hex[:8]}@example.in"
        mobile = "+91 70" + str(uuid.uuid4().int)[:8]
        r_res = self.client.post("/api/v1/auth/register", json={
            "name": "Original Name", "email": email, "password": "Yojana@123",
            "gender": "male"
        })
        headers = {"Authorization": f"Bearer {r_res.json()['token']}"}

        # Anonymous callers cannot update a profile
        anon = self.client.patch("/api/v1/auth/profile", json={"name": "X"})
        self.assertEqual(anon.status_code, 401)

        # Update every editable field
        upd = self.client.patch("/api/v1/auth/profile", json={
            "name": "Updated Name", "mobile": mobile, "gender": "other", "preferred_lang": "hi-IN"
        }, headers=headers)
        self.assertEqual(upd.status_code, 200)
        user = upd.json()
        self.assertEqual(user["name"], "Updated Name")
        self.assertEqual(user["mobile"], mobile)
        self.assertEqual(user["gender"], "other")
        self.assertEqual(user["preferred_lang"], "hi-IN")
        self.assertEqual(user["role"], "citizen")
        self.assertTrue(user["created_at"])

        # /me reflects the change
        me_res = self.client.get("/api/v1/auth/me", headers=headers)
        self.assertEqual(me_res.json()["name"], "Updated Name")

        # Invalid name is rejected with the generic 422
        bad = self.client.patch("/api/v1/auth/profile", json={"name": "Bad <script>"}, headers=headers)
        self.assertEqual(bad.status_code, 422)
        self.assertEqual(bad.json()["detail"], "Invalid input. Please check the fields and try again.")

        # Another account cannot claim the same mobile number
        other_res = self.client.post("/api/v1/auth/register", json={
            "name": "Other", "email": f"prof2-{uuid.uuid4().hex[:6]}@example.in",
            "password": "Yojana@123"})
        other_headers = {"Authorization": f"Bearer {other_res.json()['token']}"}
        dup = self.client.patch("/api/v1/auth/profile", json={"mobile": mobile}, headers=other_headers)
        self.assertEqual(dup.status_code, 409)

        # Email and role are not editable through this endpoint
        self.assertEqual(upd.json()["email"], email)
        role_res = self.client.patch("/api/v1/auth/profile", json={"role": "admin"}, headers=headers)
        self.assertEqual(role_res.status_code, 422)

    def test_admin_user_management_sessions_apps_and_pdf(self):
        admin_headers, _ = self._make_staff_account("admin")
        email = f"managed-{uuid.uuid4().hex[:8]}@example.in"

        created = self.client.post("/api/v1/admin/users", headers=admin_headers, json={
            "name": "Managed Citizen", "email": email, "password": "Yojana@123",
            "role": "citizen", "mobile": "+91 90123 45678", "gender": "female",
            "state_code": "GJ", "preferred_lang": "gu-IN",
        })
        self.assertEqual(created.status_code, 200, created.text)
        user_id = created.json()["user_id"]
        self.assertTrue(created.json()["active"])
        self.assertEqual(created.json()["application_count"], 0)

        duplicate = self.client.post("/api/v1/admin/users", headers=admin_headers, json={
            "name": "Duplicate", "email": email, "password": "Yojana@123",
        })
        self.assertEqual(duplicate.status_code, 409)

        login = self.client.post("/api/v1/auth/login", json={
            "email": email, "password": "Yojana@123",
        })
        self.assertEqual(login.status_code, 200)
        user_headers = {"Authorization": f"Bearer {login.json()['token']}"}
        applied = self.client.post(
            "/api/v1/applications", headers=user_headers, json={"scheme_code": "PMAY-G"}
        )
        self.assertEqual(applied.status_code, 200)
        self.assertEqual(self.client.post("/api/v1/auth/logout", headers=user_headers).status_code, 200)

        detail = self.client.get(f"/api/v1/admin/users/{user_id}", headers=admin_headers)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["applications"][0]["scheme_code"], "PMAY-G")
        self.assertEqual(detail.json()["applications"][0]["status"], "started")
        self.assertGreaterEqual(len(detail.json()["sessions"]), 1)
        self.assertEqual(detail.json()["sessions"][0]["status"], "signed_out")
        self.assertTrue(detail.json()["sessions"][0]["logout_at"])

        report = self.client.get(
            f"/api/v1/admin/users/{user_id}/report.pdf", headers=admin_headers
        )
        self.assertEqual(report.status_code, 200)
        self.assertTrue(report.content.startswith(b"%PDF"))

        updated = self.client.patch(f"/api/v1/admin/users/{user_id}", headers=admin_headers, json={
            "name": "Managed Citizen Updated", "role": "admin",
        })
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["role"], "admin")
        demoted = self.client.patch(
            f"/api/v1/admin/users/{user_id}", headers=admin_headers, json={"role": "citizen"}
        )
        self.assertEqual(demoted.status_code, 200)

        deleted = self.client.delete(f"/api/v1/admin/users/{user_id}", headers=admin_headers)
        self.assertEqual(deleted.status_code, 200)
        blocked_login = self.client.post("/api/v1/auth/login", json={
            "email": email, "password": "Yojana@123",
        })
        self.assertEqual(blocked_login.status_code, 403)
        self.assertIn("deactivated", blocked_login.json()["detail"].lower())
        archived = self.client.get(f"/api/v1/admin/users/{user_id}", headers=admin_headers)
        self.assertFalse(archived.json()["active"])
        self.assertEqual(archived.json()["application_count"], 1)

        reactivated = self.client.patch(
            f"/api/v1/admin/users/{user_id}", headers=admin_headers, json={"active": True}
        )
        self.assertEqual(reactivated.status_code, 200)
        self.assertTrue(reactivated.json()["active"])
        self.assertEqual(self.client.post("/api/v1/auth/login", json={
            "email": email, "password": "Yojana@123",
        }).status_code, 200)

        listing = self.client.get("/api/v1/admin/users", headers=admin_headers)
        self.assertEqual(listing.status_code, 200)
        self.assertIsNotNone(next((u for u in listing.json()["users"] if u["user_id"] == user_id), None))

        admin_me = self.client.get("/api/v1/auth/me", headers=admin_headers).json()
        self.assertEqual(
            self.client.delete(f"/api/v1/admin/users/{admin_me['user_id']}", headers=admin_headers).status_code,
            409,
        )
        self.assertEqual(self.client.get("/api/v1/admin/users").status_code, 401)

    def test_admin_scheme_management(self):
        """Admin can create, edit, publish, unpublish and delete schemes; others cannot."""
        admin_headers, admin_email = self._make_staff_account("admin")

        # The curator and approver roles no longer exist at all
        for dead_role in ("curator", "approver"):
            gone = self.client.post("/api/v1/auth/register", json={
                "name": "Ghost Officer", "email": f"cur-{dead_role}-{uuid.uuid4().hex[:6]}@gov.in",
                "password": "Yojana@123", "role": dead_role})
            self.assertEqual(gone.status_code, 422)

        # Citizens (the only non-staff role) cannot manage schemes either
        citizen_email = f"nocreate-{uuid.uuid4().hex[:8]}@example.in"
        c_res = self.client.post("/api/v1/auth/register", json={
            "name": "No Manage", "email": citizen_email, "password": "Yojana@123"})
        citizen_headers = {"Authorization": f"Bearer {c_res.json()['token']}"}
        denied = self.client.post("/api/v1/admin/schemes", json={
            "scheme_code": "X-1", "name_en": "X Scheme", "ministry": "X Ministry",
            "category": "agriculture", "benefit_summary": "Test benefit for X.",
            "official_url": "https://x.gov.in"}, headers=citizen_headers)
        self.assertEqual(denied.status_code, 403)
        citizen_list = self.client.get("/api/v1/admin/schemes", headers=citizen_headers)
        self.assertEqual(citizen_list.status_code, 403)

        # Create with criteria → draft, not in the public catalogue
        create = self.client.post("/api/v1/admin/schemes", json={
            "scheme_code": "TEST-SCH", "name_en": "Test Welfare Scheme",
            "ministry": "Ministry of Testing", "jurisdiction": "GJ",
            "category": "education", "benefit_summary": "A scheme created by the admin console test.",
            "official_url": "https://test.gov.in",
            "criteria": [
                {"fact_key": "state_code", "op": "text_in_ci", "value": "GJ"},
                {"fact_key": "annual_income", "op": "num_lte", "value": "250000"},
            ]}, headers=admin_headers)
        self.assertEqual(create.status_code, 200)

        detail = self.client.get("/api/v1/admin/schemes/TEST-SCH", headers=admin_headers).json()
        self.assertEqual(detail["lifecycle_state"], "draft")
        self.assertFalse(detail["has_published"])
        self.assertEqual(len(detail["criteria"]), 2)

        public = self.client.get("/api/v1/schemes").json()
        self.assertIsNone(next((s for s in public["schemes"] if s["scheme_code"] == "TEST-SCH"), None))

        # Publishing without criteria is blocked; with criteria it works
        pub = self.client.post("/api/v1/admin/schemes/TEST-SCH/publish", headers=admin_headers)
        self.assertEqual(pub.status_code, 200)
        public2 = self.client.get("/api/v1/schemes?category=education").json()
        self.assertIsNotNone(next((s for s in public2["schemes"] if s["scheme_code"] == "TEST-SCH"), None))

        # A Gujarat student under the income ceiling is eligible for it
        decide = self.client.post("/api/v1/screening/decide", json={
            "confirmed_facts": {
                "occupation": {"value": "student", "confirmed": True},
                "state_code": {"value": "GJ", "confirmed": True},
                "annual_income": {"value": 200000, "confirmed": True}
            }})
        results = {r["scheme_code"]: r["verdict"] for r in decide.json()["results"]}
        self.assertEqual(results["TEST-SCH"], "eligible")
        # Each scheme result carries its own reference; grab TEST-SCH's
        tsch_ref = next(r["reference"] for r in decide.json()["results"] if r["scheme_code"] == "TEST-SCH")

        # Editing criteria on a published scheme creates a pending draft;
        # the old decision still replays bit for bit against its pinned version
        edit = self.client.patch("/api/v1/admin/schemes/TEST-SCH", json={
            "scheme_code": "TEST-SCH", "name_en": "Test Welfare Scheme",
            "ministry": "Ministry of Testing", "jurisdiction": "GJ",
            "category": "education", "benefit_summary": "A scheme created by the admin console test.",
            "official_url": "https://test.gov.in",
            "criteria": [{"fact_key": "annual_income", "op": "num_lte", "value": "100000"}],
        }, headers=admin_headers)
        self.assertEqual(edit.status_code, 200)
        detail2 = self.client.get("/api/v1/admin/schemes/TEST-SCH", headers=admin_headers).json()
        self.assertTrue(detail2["pending_draft"])

        ref = tsch_ref
        replay = self.client.post(f"/api/v1/admin/decisions/{ref}/replay",
                                  json={"reference": ref, "mode": "as_decided"}, headers=admin_headers)
        self.assertEqual(replay.status_code, 200)
        self.assertTrue(replay.json()["matches_original"])

        # Publish the tighter draft → the same facts no longer qualify
        pub2 = self.client.post("/api/v1/admin/schemes/TEST-SCH/publish", headers=admin_headers)
        self.assertEqual(pub2.status_code, 200)
        decide2 = self.client.post("/api/v1/screening/decide", json={
            "confirmed_facts": {
                "occupation": {"value": "student", "confirmed": True},
                "state_code": {"value": "GJ", "confirmed": True},
                "annual_income": {"value": 200000, "confirmed": True}
            }})
        results2 = {r["scheme_code"]: r["verdict"] for r in decide2.json()["results"]}
        self.assertEqual(results2["TEST-SCH"], "not_eligible")

        # current_rules replay re-judges the old facts against the NEW published
        # rules → divergence; as_decided still matches bit for bit
        cur = self.client.post(f"/api/v1/admin/decisions/{ref}/replay",
                               json={"reference": ref, "mode": "current_rules"}, headers=admin_headers)
        self.assertEqual(cur.status_code, 200)
        self.assertFalse(cur.json()["matches_original"])
        self.assertEqual(cur.json()["replayed_verdict"], "not_eligible")
        self.assertEqual(cur.json()["divergence_cause"], "rule_amendment")
        replay2 = self.client.post(f"/api/v1/admin/decisions/{ref}/replay",
                                   json={"reference": ref, "mode": "as_decided"}, headers=admin_headers)
        self.assertTrue(replay2.json()["matches_original"])

        # Unpublish hides it from the catalogue again
        unpub = self.client.post("/api/v1/admin/schemes/TEST-SCH/unpublish", headers=admin_headers)
        self.assertEqual(unpub.status_code, 200)
        public3 = self.client.get("/api/v1/schemes").json()
        self.assertIsNone(next((s for s in public3["schemes"] if s["scheme_code"] == "TEST-SCH"), None))

        # A published scheme with decisions cannot be deleted
        blocked = self.client.delete("/api/v1/admin/schemes/TEST-SCH", headers=admin_headers)
        self.assertEqual(blocked.status_code, 409)
        blocked2 = self.client.delete("/api/v1/admin/schemes/PM-KISAN", headers=admin_headers)
        self.assertEqual(blocked2.status_code, 409)

        # A scheme with no applications or decisions deletes cleanly
        self.client.post("/api/v1/admin/schemes", json={
            "scheme_code": "TEST-DEL", "name_en": "Disposable Scheme",
            "ministry": "Ministry of Testing", "category": "housing",
            "benefit_summary": "A scheme that exists only to be deleted.",
            "official_url": "https://del.gov.in"}, headers=admin_headers)
        delete = self.client.delete("/api/v1/admin/schemes/TEST-DEL", headers=admin_headers)
        self.assertEqual(delete.status_code, 200)
        gone = self.client.get("/api/v1/admin/schemes/TEST-DEL", headers=admin_headers)
        self.assertEqual(gone.status_code, 404)

    def test_states_and_state_wise_schemes(self):
        """23 states seeded, /states endpoint works, and the state filter
        returns a state's schemes plus central ones."""
        s_res = self.client.get("/api/v1/states")
        self.assertEqual(s_res.status_code, 200)
        codes = {s["state_code"] for s in s_res.json()["states"]}
        self.assertIn("BR", codes)
        self.assertIn("WB", codes)
        self.assertGreaterEqual(len(codes), 20)

        # New state-wise scheme seeded for Bihar
        all_res = self.client.get("/api/v1/schemes").json()
        br_scheme = next((s for s in all_res["schemes"] if s["scheme_code"] == "BR-CCC"), None)
        self.assertIsNotNone(br_scheme)

        # Filter by Bihar → BR-CCC + central schemes, no GJ-SFS
        br_res = self.client.get("/api/v1/schemes?state=BR").json()
        br_codes = {s["scheme_code"] for s in br_res["schemes"]}
        self.assertIn("BR-CCC", br_codes)
        self.assertIn("PM-KISAN", br_codes)
        self.assertNotIn("GJ-SFS", br_codes)

        # Filter by Gujarat → GJ-SFS shows, BR-CCC does not
        gj_res = self.client.get("/api/v1/schemes?state=GJ").json()
        gj_codes = {s["scheme_code"] for s in gj_res["schemes"]}
        self.assertIn("GJ-SFS", gj_codes)
        self.assertNotIn("BR-CCC", gj_codes)

    def test_notifications(self):
        """Admin broadcasts + approve/reject status changes reach the citizen bell."""
        admin_headers, _ = self._make_staff_account("admin")
        email = f"notif-{uuid.uuid4().hex[:8]}@example.in"
        r_res = self.client.post("/api/v1/auth/register", json={
            "name": "Notif Citizen", "email": email, "password": "Yojana@123"})
        citizen_headers = {"Authorization": f"Bearer {r_res.json()['token']}"}

        # Admin broadcasts to all citizens
        b_res = self.client.post("/api/v1/admin/notifications", json={
            "title": "New scheme announced",
            "body": "A new education scheme is now open for applications."
        }, headers=admin_headers)
        self.assertEqual(b_res.status_code, 200)
        self.assertGreaterEqual(b_res.json()["delivered_to"], 1)

        # Citizen sees it, unread
        list_res = self.client.get("/api/v1/notifications", headers=citizen_headers)
        self.assertEqual(list_res.status_code, 200)
        feed = list_res.json()
        self.assertGreaterEqual(feed["unread"], 1)
        notif = next((n for n in feed["notifications"] if n["title"] == "New scheme announced"), None)
        self.assertIsNotNone(notif)

        # Citizens cannot send broadcasts (admin only)
        denied = self.client.post("/api/v1/admin/notifications", json={
            "title": "Nope", "body": "Only admins can broadcast."}, headers=citizen_headers)
        self.assertEqual(denied.status_code, 403)

        # Citizen applies; the admin rejects the application → automatic notification
        apply_res = self.client.post("/api/v1/applications", json={"scheme_code": "PM-KISAN"},
                                     headers=citizen_headers)
        application_id = apply_res.json()["application_id"]
        rej = self.client.patch(f"/api/v1/admin/applications/{application_id}/status",
                                json={"status": "rejected"}, headers=admin_headers)
        self.assertEqual(rej.status_code, 200)

        feed2 = self.client.get("/api/v1/notifications", headers=citizen_headers).json()
        status_notif = next((n for n in feed2["notifications"] if n["kind"] == "application_status"), None)
        self.assertIsNotNone(status_notif)
        self.assertIn("rejected", status_notif["title"].lower())

        # The admin can change the status again (approved)
        appr = self.client.patch(f"/api/v1/admin/applications/{application_id}/status",
                                 json={"status": "approved"}, headers=admin_headers)
        self.assertEqual(appr.status_code, 200)

        # Mark one notification read, then mark all read
        before_read = self.client.get("/api/v1/notifications", headers=citizen_headers).json()
        nid = before_read["notifications"][0]["notification_id"]
        read_res = self.client.post(f"/api/v1/notifications/{nid}/read", headers=citizen_headers)
        self.assertEqual(read_res.status_code, 200)
        after_one = self.client.get("/api/v1/notifications", headers=citizen_headers).json()
        self.assertEqual(after_one["unread"], before_read["unread"] - 1)

        all_read = self.client.post("/api/v1/notifications/read-all", headers=citizen_headers)
        self.assertEqual(all_read.status_code, 200)
        after_all = self.client.get("/api/v1/notifications", headers=citizen_headers).json()
        self.assertEqual(after_all["unread"], 0)

        # Broadcast to a specific email only reaches that person
        target = self.client.post("/api/v1/admin/notifications", json={
            "title": "Personal reminder",
            "body": "Please complete your application form.",
            "recipient_email": email
        }, headers=admin_headers)
        self.assertEqual(target.status_code, 200)
        self.assertEqual(target.json()["delivered_to"], 1)

        # Admin can list the broadcasts it sent
        sent = self.client.get("/api/v1/admin/notifications", headers=admin_headers)
        self.assertEqual(sent.status_code, 200)
        self.assertGreaterEqual(sent.json()["count"], 1)

        # Unknown recipient email is rejected
        miss = self.client.post("/api/v1/admin/notifications", json={
            "title": "Ghost", "body": "Nobody home.", "recipient_email": "ghost@nowhere.in"},
            headers=admin_headers)
        self.assertEqual(miss.status_code, 404)

    def test_ai_assistant_chat(self):
        """The assistant chat ranks published schemes for a multilingual question."""
        chat = self.client.post("/api/v1/assistant/chat", json={
            "message": "बिहार में छात्र के लिए योजना बताओ", "lang": "hi-IN"})
        self.assertEqual(chat.status_code, 200)
        codes = [s["scheme_code"] for s in chat.json()["schemes"]]
        self.assertIn("BR-CCC", codes)
        self.assertNotIn("KCC", codes)  # state context must not add unrelated central schemes
        self.assertTrue(chat.json()["reply"])
        self.assertEqual(chat.json()["mode"], "catalogue")

        # Follow-up questions retain intent but let the latest state override
        # the previous one, instead of recommending another state's scheme.
        follow_up = self.client.post("/api/v1/assistant/chat", json={
            "message": "What about Gujarat?", "lang": "en-IN",
            "history": [{"role": "user", "content": "schemes for a student in Bihar"}],
        })
        self.assertEqual(follow_up.status_code, 200)
        follow_codes = {s["scheme_code"] for s in follow_up.json()["schemes"]}
        self.assertIn("MYSY-GJ", follow_codes)
        self.assertNotIn("BR-CCC", follow_codes)
        self.assertNotIn("GJ-SFS", follow_codes)

        empty = self.client.post("/api/v1/assistant/chat", json={
            "message": "xyzzy", "lang": "en-IN"})
        self.assertEqual(empty.status_code, 200)
        self.assertEqual(empty.json()["schemes"], [])

    def test_anonymous_session_and_consent(self):
        # 1. Create anonymous session
        s_res = self.client.post("/api/v1/session/anonymous")
        self.assertEqual(s_res.status_code, 200)
        anon_id = s_res.json()["anon_session_id"]
        self.assertTrue(bool(anon_id))

        # 2. Get consent notice in Gujarati
        n_res = self.client.get("/api/v1/consent/notice?lang=gu-IN")
        self.assertEqual(n_res.status_code, 200)
        self.assertIn("યોજનામિત્ર", n_res.json()["body_text"])

        # 3. Grant consent
        c_res = self.client.post("/api/v1/consent/record", json={
            "anon_session_id": anon_id,
            "notice_id": "notice-2026-08-v3",
            "notice_lang": "gu-IN",
            "purpose": "eligibility_screening",
            "action": "granted"
        })
        self.assertEqual(c_res.status_code, 200)

        # Consent must belong to exactly one identity; database CHECK failures
        # must be caught as validation errors rather than leaking as 500s.
        no_identity = self.client.post("/api/v1/consent/record", json={
            "notice_id": "notice-2026-08-v3", "notice_lang": "en-IN",
            "purpose": "eligibility_screening", "action": "granted",
        })
        self.assertEqual(no_identity.status_code, 422)

    def test_anonymous_session_expiry_and_budgets(self):
        from app.config import ANON_CHECK_BUDGET, ANON_EXTRACT_BUDGET
        from app.db import get_connection

        anon_id = self.client.post("/api/v1/session/anonymous").json()["anon_session_id"]
        conn = get_connection()
        conn.execute(
            "UPDATE anon_session SET extract_calls = ?, check_calls = ? WHERE anon_session_id = ?",
            (ANON_EXTRACT_BUDGET, ANON_CHECK_BUDGET, anon_id),
        )
        conn.commit()
        conn.close()

        extract_limited = self.client.post("/api/v1/chat/extract", json={
            "utterance": "farmer in Gujarat", "anon_session_id": anon_id,
        })
        self.assertEqual(extract_limited.status_code, 429)
        check_limited = self.client.post("/api/v1/screening/decide", json={
            "anon_session_id": anon_id,
            "confirmed_facts": {"occupation": {"value": "farmer", "confirmed": True}},
        })
        self.assertEqual(check_limited.status_code, 429)

        expired_id = self.client.post("/api/v1/session/anonymous").json()["anon_session_id"]
        conn = get_connection()
        conn.execute(
            "UPDATE anon_session SET expires_at = datetime('now', '-1 second') WHERE anon_session_id = ?",
            (expired_id,),
        )
        conn.commit()
        conn.close()
        expired = self.client.post("/api/v1/chat/extract", json={
            "utterance": "student", "anon_session_id": expired_id,
        })
        self.assertEqual(expired.status_code, 410)

        both_identities = self.client.post("/api/v1/screening/decide", json={
            "anon_session_id": anon_id,
            "citizen_id": str(uuid.uuid4()),
            "confirmed_facts": {},
        })
        self.assertEqual(both_identities.status_code, 422)

    def test_e2e_extraction_and_decision(self):
        session_res = self.client.post("/api/v1/session/anonymous")
        anon_id = session_res.json()["anon_session_id"]

        # 1. Extract facts from Gujarati utterance
        e_res = self.client.post("/api/v1/chat/extract", json={
            "utterance": "હું ગુજરાતનો ખેડૂત છું, મારી પાસે 3 વીઘા જમીન છે અને ટેક્સ ભરતો નથી",
            "lang": "gu-IN", "anon_session_id": anon_id,
        })
        self.assertEqual(e_res.status_code, 200)
        facts = e_res.json()["extracted_facts"]
        self.assertEqual(facts["occupation"], "farmer")
        self.assertEqual(facts["state_code"], "GJ")
        self.assertEqual(facts["land_holding"], 3.0)
        self.assertEqual(facts["land_unit"], "vigha")

        # 2. Submit confirmed facts to decision engine
        d_res = self.client.post("/api/v1/screening/decide", json={
            "anon_session_id": anon_id,
            "confirmed_facts": {
                "occupation": {"value": "farmer", "confirmed": True},
                "state_code": {"value": "GJ", "confirmed": True},
                "land_holding": {"value": 3.0, "unit_code": "vigha", "variant": "default", "confirmed": True},
                "is_income_tax_payer": {"value": False, "confirmed": True}
            }
        })
        self.assertEqual(d_res.status_code, 200)
        data = d_res.json()
        ref = data["reference"]
        self.assertEqual(len(ref), 26)

        # Verify scheme results: GJ-SFS (Small Farmer Subsidy) should be ELIGIBLE
        gj_sfs = next((s for s in data["results"] if s["scheme_code"] == "GJ-SFS"), None)
        self.assertIsNotNone(gj_sfs)
        self.assertEqual(gj_sfs["verdict"], "eligible")

        # 3. Replay the reference as staff (bit-for-bit parity)
        staff_headers, _ = self._make_staff_account("admin")
        r_res = self.client.post(f"/api/v1/admin/decisions/{ref}/replay", json={
            "reference": ref,
            "mode": "as_decided"
        }, headers=staff_headers)
        self.assertEqual(r_res.status_code, 200)
        self.assertTrue(r_res.json()["matches_original"])

        # 4. Test DPDP s12 erasure
        era_res = self.client.post("/api/v1/dpdp/erasure", json={
            "otp_code": "123456", "anon_session_id": anon_id,
        })
        self.assertEqual(era_res.status_code, 200)
        self.assertEqual(era_res.json()["status"], "completed")
        self.assertGreater(era_res.json()["rows_purged"], 0)

    def test_screening_rejects_string_booleans(self):
        response = self.client.post("/api/v1/screening/decide", json={
            "confirmed_facts": {
                "is_income_tax_payer": {"value": "false", "confirmed": True},
            },
        })
        self.assertEqual(response.status_code, 422)

    def test_erasure_is_scoped_to_one_anonymous_session(self):
        session_ids = [
            self.client.post("/api/v1/session/anonymous").json()["anon_session_id"]
            for _ in range(2)
        ]
        for anon_id in session_ids:
            decision = self.client.post("/api/v1/screening/decide", json={
                "anon_session_id": anon_id,
                "confirmed_facts": {
                    "occupation": {"value": "farmer", "confirmed": True},
                    "state_code": {"value": "GJ", "confirmed": True},
                },
            })
            self.assertEqual(decision.status_code, 200)

        missing_target = self.client.post("/api/v1/dpdp/erasure", json={"otp_code": "123456"})
        self.assertEqual(missing_target.status_code, 400)

        first = self.client.post("/api/v1/dpdp/erasure", json={
            "otp_code": "123456", "anon_session_id": session_ids[0],
        })
        self.assertEqual(first.status_code, 200)
        self.assertGreater(first.json()["rows_purged"], 0)

        # If the first request had used the old global UPDATE, this second
        # session would have nothing left to erase.
        second = self.client.post("/api/v1/dpdp/erasure", json={
            "otp_code": "123456", "anon_session_id": session_ids[1],
        })
        self.assertEqual(second.status_code, 200)
        self.assertGreater(second.json()["rows_purged"], 0)

if __name__ == "__main__":
    unittest.main()

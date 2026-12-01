import re
import sqlite3
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier

from werkzeug.security import check_password_hash

from inseta import create_app


class AuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.config = {
            "TESTING": True,
            "SECRET_KEY": "isolated-test-key",
            "DATABASE": str(Path(self.temporary.name) / "test.sqlite3"),
        }
        self.app = create_app(self.config)
        self.client = self.app.test_client()

    def tearDown(self):
        self.temporary.cleanup()

    def csrf(self, client=None, path="/login"):
        response = (client or self.client).get(path)
        return re.search(r'name="csrf_token" value="([^"]+)"', response.get_data(as_text=True)).group(1)

    def signup(self, client=None, **overrides):
        client = client or self.client
        data = {
            "name": "Ana Silva", "email": "ana@example.com", "password": "Seguro123!",
            "password_confirmation": "Seguro123!", "csrf_token": self.csrf(client, "/cadastro"),
        }
        data.update(overrides)
        return client.post("/cadastro", data=data)

    def login(self, client=None, **overrides):
        client = client or self.client
        data = {"email": "ana@example.com", "password": "Seguro123!", "csrf_token": self.csrf(client)}
        data.update(overrides)
        return client.post("/login", data=data)

    def query(self, sql, parameters=()):
        with closing(sqlite3.connect(self.config["DATABASE"])) as database:
            database.row_factory = sqlite3.Row
            return database.execute(sql, parameters).fetchall()

    def test_all_private_routes_require_authentication(self):
        for path in ("/", "/dashboard", "/conta"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response.location, "/login")
                self.assertNotIn(b"ana@example.com", response.data)

    def test_signup_persists_only_a_password_hash(self):
        response = self.signup()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/login")
        user = self.query("SELECT * FROM users")[0]
        self.assertEqual(user["name"], "Ana Silva")
        self.assertNotEqual(user["password_hash"], "Seguro123!")
        self.assertTrue(check_password_hash(user["password_hash"], "Seguro123!"))
        self.assertEqual(len(self.query("SELECT * FROM sessions")), 0)

    def test_signup_validates_required_fields_on_the_server(self):
        response = self.signup(name="  ", email="", password="", password_confirmation="")
        self.assertEqual(response.status_code, 422)
        self.assertIn("Informe seu nome", response.get_data(as_text=True))
        self.assertEqual(self.query("SELECT * FROM users"), [])

    def test_signup_validates_email_password_lengths_and_confirmation(self):
        cases = (
            {"email": "invalido"}, {"password": "curta", "password_confirmation": "curta"},
            {"password_confirmation": "Diferente123"}, {"name": "N" * 81},
            {"email": "a" * 250 + "@e.com"},
            {"password": "x" * 129, "password_confirmation": "x" * 129},
            {"password": " " * 8, "password_confirmation": " " * 8},
        )
        for values in cases:
            with self.subTest(values=values):
                self.assertEqual(self.signup(**values).status_code, 422)
        self.assertEqual(self.query("SELECT * FROM users"), [])

    def test_duplicate_email_is_normalized_and_rejected(self):
        self.signup(email=" Ana@Example.COM ")
        response = self.signup(email="ANA@example.com")
        self.assertEqual(response.status_code, 409)
        self.assertIn("já tem uma conta", response.get_data(as_text=True))
        self.assertEqual(len(self.query("SELECT * FROM users")), 1)
        self.assertEqual(self.query("SELECT email FROM users")[0]["email"], "ana@example.com")

    def test_concurrent_signup_cannot_duplicate_an_email(self):
        barrier = Barrier(2)

        def register():
            with self.app.test_client() as client:
                token = self.csrf(client, "/cadastro")
                barrier.wait(timeout=10)
                return client.post("/cadastro", data={
                    "name": "Ana Silva", "email": "ana@example.com", "password": "Seguro123!",
                    "password_confirmation": "Seguro123!", "csrf_token": token,
                }).status_code

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: register(), range(2)))
        self.assertEqual(sorted(results), [302, 409])
        self.assertEqual(len(self.query("SELECT * FROM users")), 1)

    def test_wrong_password_and_unknown_email_return_same_clear_error(self):
        self.signup()
        for values in ({"password": "Incorreta123"}, {"email": "desconhecido@example.com"}):
            response = self.login(**values)
            self.assertEqual(response.status_code, 401)
            self.assertIn("E-mail ou senha incorretos", response.get_data(as_text=True))
            self.assertEqual(self.client.get("/dashboard").status_code, 302)

    def test_empty_login_and_sql_injection_fail(self):
        self.signup()
        self.assertEqual(self.login(email="", password="").status_code, 422)
        self.assertEqual(self.login(email="' OR 1=1 --").status_code, 401)
        self.assertEqual(self.client.get("/dashboard").status_code, 302)

    def test_successful_login_redirects_and_displays_the_current_user(self):
        self.signup()
        response = self.login(email="ANA@EXAMPLE.COM")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/dashboard")
        page = self.client.get("/dashboard")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Olá, Ana", page.get_data(as_text=True))
        self.assertIn("ana@example.com", page.get_data(as_text=True))
        self.assertEqual(self.client.get("/conta").status_code, 200)
        self.assertEqual(self.client.get("/login").location, "/dashboard")
        self.assertEqual(self.client.get("/cadastro").location, "/dashboard")

    def test_accounts_do_not_expose_other_users(self):
        self.signup()
        self.signup(name="Bruno Santos", email="bruno@example.com")
        self.login()
        for path in ("/dashboard", "/conta"):
            page = self.client.get(path).get_data(as_text=True)
            self.assertIn("ana@example.com", page)
            self.assertNotIn("bruno@example.com", page)
            self.assertNotIn("Bruno Santos", page)

    def test_user_content_is_escaped_and_passwords_are_never_refilled(self):
        self.signup(name='<script>alert("x")</script>')
        self.login()
        page = self.client.get("/conta").get_data(as_text=True)
        self.assertNotIn('<script>alert("x")</script>', page)
        self.assertIn("&lt;script&gt;", page)
        self.client.post("/logout", data={"csrf_token": self.csrf(path="/conta")})
        failed = self.signup(password_confirmation="errada").get_data(as_text=True)
        self.assertNotIn("Seguro123!", failed)

    def test_csrf_is_required_for_every_mutation(self):
        for path in ("/cadastro", "/login", "/logout"):
            for token in (None, "forjado", "☀"):
                with self.subTest(path=path, token=token):
                    self.csrf()
                    data = {} if token is None else {"csrf_token": token}
                    self.assertEqual(self.client.post(path, data=data).status_code, 400)

    def test_login_rotates_csrf_and_stores_only_hashed_session_token(self):
        self.signup()
        old_csrf = self.csrf()
        self.login()
        new_csrf = self.csrf(path="/dashboard")
        self.assertNotEqual(old_csrf, new_csrf)
        with self.client.session_transaction() as browser_session:
            raw_token = browser_session["auth_token"]
        saved = self.query("SELECT * FROM sessions")[0]
        self.assertNotEqual(saved["token_hash"], raw_token)
        self.assertEqual(len(saved["token_hash"]), 64)
        self.assertEqual(saved["expires_at"] - saved["created_at"], 8 * 60 * 60)

    def test_logout_revokes_session_even_with_replayed_old_cookie(self):
        self.signup()
        self.login()
        csrf = self.csrf(path="/dashboard")
        old_cookie = self.client.get_cookie("session").value
        response = self.client.post("/logout", data={"csrf_token": csrf})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/login")
        self.assertEqual(self.query("SELECT * FROM sessions"), [])
        for path in ("/dashboard", "/conta"):
            self.assertEqual(self.client.get(path).location, "/login")
        self.client.set_cookie("session", old_cookie)
        self.assertEqual(self.client.get("/dashboard").location, "/login")

    def test_logout_requires_post(self):
        self.assertEqual(self.client.get("/logout").status_code, 405)

    def test_expired_and_forged_sessions_cannot_open_private_pages(self):
        self.signup()
        self.login()
        with closing(sqlite3.connect(self.config["DATABASE"])) as database:
            with database:
                database.execute("UPDATE sessions SET expires_at = ?", (int(time.time()) - 1,))
        self.assertEqual(self.client.get("/dashboard").location, "/login")
        with self.client.session_transaction() as browser_session:
            browser_session["auth_token"] = "forged-token"
        self.assertEqual(self.client.get("/conta").location, "/login")

    def test_users_and_sessions_survive_application_restart(self):
        self.signup()
        self.login()
        old_cookie = self.client.get_cookie("session").value
        restarted_app = create_app(self.config)
        restarted_client = restarted_app.test_client()
        restarted_client.set_cookie("session", old_cookie)
        self.assertEqual(restarted_client.get("/dashboard").status_code, 200)
        restarted_client.delete_cookie("session")
        self.assertEqual(self.login(client=restarted_client).status_code, 302)
        self.assertEqual(len(self.query("SELECT * FROM users")), 1)

    def test_security_headers_and_cookie_flags(self):
        response = self.client.get("/login")
        self.assertEqual(response.headers["Cache-Control"], "no-store, private")
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")
        self.assertIn("frame-ancestors 'none'", response.headers["Content-Security-Policy"])
        cookie = response.headers["Set-Cookie"]
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)

    def test_database_initialization_is_idempotent(self):
        self.signup()
        result = self.app.test_cli_runner().invoke(args=["init-db"])
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(len(self.query("SELECT * FROM users")), 1)


if __name__ == "__main__":
    unittest.main()

import hashlib
import hmac
import re
import secrets
import sqlite3
import time
from functools import wraps

from flask import (
    Blueprint, abort, current_app, flash, g, redirect, render_template,
    request, session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db

bp = Blueprint("auth", __name__)
# Mesmo trabalho de verificação quando o e-mail não existe.
DUMMY_HASH = generate_password_hash(secrets.token_urlsafe(32))
EMAIL_PATTERN = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")


def token_hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


@bp.app_context_processor
def csrf_context():
    return {"csrf_token": csrf_token}


@bp.before_app_request
def load_user_and_check_csrf():
    g.user = None
    g.login_session = None
    token = session.get("auth_token")
    if token:
        database = get_db()
        login_session = database.execute(
            "SELECT * FROM sessions WHERE token_hash = ? AND expires_at > ?",
            (token_hash(token), int(time.time())),
        ).fetchone()
        if login_session:
            g.user = database.execute(
                "SELECT id, name, email, created_at, last_login_at FROM users WHERE id = ?",
                (login_session["user_id"],),
            ).fetchone()
            g.login_session = login_session
        if not g.user:
            session.clear()
    if request.method == "POST":
        expected = session.get("csrf_token", "")
        supplied = request.form.get("csrf_token", "")
        if not expected or not hmac.compare_digest(expected.encode("utf-8"), supplied.encode("utf-8")):
            abort(400)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Entre na sua conta para acessar esta página.", "info")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


@bp.route("/cadastro", methods=["GET", "POST"])
def signup():
    if g.user:
        return redirect(url_for("dashboard.index"))
    values = {"name": "", "email": ""}
    errors = {}
    status = 200
    if request.method == "POST":
        values["name"] = " ".join(request.form.get("name", "").split())
        values["email"] = request.form.get("email", "").strip().casefold()
        password = request.form.get("password", "")
        confirmation = request.form.get("password_confirmation", "")
        if not 2 <= len(values["name"]) <= 80:
            errors["name"] = "Informe seu nome, com 2 a 80 caracteres."
        if len(values["email"]) > 254 or not EMAIL_PATTERN.fullmatch(values["email"]):
            errors["email"] = "Informe um e-mail válido."
        if not 8 <= len(password) <= 128 or not password.strip():
            errors["password"] = "Use uma senha com 8 a 128 caracteres."
        if password != confirmation:
            errors["password_confirmation"] = "As senhas precisam ser iguais."
        if errors:
            status = 422
        else:
            database = get_db()
            try:
                with database:
                    database.execute(
                        "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
                        (values["name"], values["email"], generate_password_hash(password), int(time.time())),
                    )
            except sqlite3.IntegrityError:
                errors["email"] = "Este e-mail já tem uma conta. Faça login para continuar."
                status = 409
            else:
                session.clear()
                flash("Conta criada com sucesso! Entre com seu e-mail e senha.", "success")
                return redirect(url_for("auth.login"))
    return render_template("signup.html", values=values, errors=errors), status


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("dashboard.index"))
    email = ""
    error = None
    status = 200
    if request.method == "POST":
        email = request.form.get("email", "").strip().casefold()
        password = request.form.get("password", "")
        if not email or not password:
            error = "Preencha seu e-mail e sua senha para entrar."
            status = 422
        elif len(email) > 254 or len(password) > 128:
            error = "E-mail ou senha incorretos. Confira seus dados e tente novamente."
            status = 401
        else:
            database = get_db()
            user = database.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            valid = check_password_hash(user["password_hash"] if user else DUMMY_HASH, password)
            if not user or not valid:
                error = "E-mail ou senha incorretos. Confira seus dados e tente novamente."
                status = 401
            else:
                now = int(time.time())
                token = secrets.token_urlsafe(32)
                with database:
                    database.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
                    database.execute(
                        "INSERT INTO sessions (token_hash, user_id, created_at, expires_at, previous_login_at) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (token_hash(token), user["id"], now, now + current_app.config["SESSION_TTL"], user["last_login_at"]),
                    )
                    database.execute("UPDATE users SET last_login_at = ? WHERE id = ?", (now, user["id"]))
                # Troca os identificadores ao autenticar, evitando fixação da sessão.
                session.clear()
                session.permanent = True
                session["auth_token"] = token
                return redirect(url_for("dashboard.index"))
    return render_template("login.html", email=email, error=error), status


@bp.post("/logout")
@login_required
def logout():
    database = get_db()
    with database:
        database.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash(session["auth_token"]),))
    session.clear()
    flash("Você saiu da sua conta com segurança. Até a próxima!", "success")
    return redirect(url_for("auth.login"))

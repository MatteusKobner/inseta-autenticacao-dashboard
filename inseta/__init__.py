import os
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import Flask, render_template

from . import db


def _local_secret(instance_path):
    """Mantém a assinatura dos cookies estável entre reinicializações locais."""
    path = Path(instance_path) / ".secret_key"
    try:
        with path.open("x", encoding="utf-8") as file:
            file.write(secrets.token_hex(32))
    except FileExistsError:
        pass
    return path.read_text(encoding="utf-8").strip()


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    app.config.from_mapping(
        DATABASE=str(Path(app.instance_path) / "inseta.sqlite3"),
        SECRET_KEY=os.environ.get("INSETA_SECRET_KEY"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("INSETA_HTTPS") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        MAX_CONTENT_LENGTH=16 * 1024,
        SESSION_TTL=8 * 60 * 60,
    )
    if test_config:
        app.config.update(test_config)
    if not app.config["SECRET_KEY"]:
        app.config["SECRET_KEY"] = _local_secret(app.instance_path)

    db.init_app(app)
    from .auth import bp as auth_bp
    from .dashboard import bp as dashboard_bp
    from .arena import bp as arena_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(arena_bp)

    @app.template_filter("localdate")
    def localdate(timestamp, include_time=False):
        if timestamp is None:
            return "Primeiro acesso"
        # Horário de Brasília (UTC-3), sem dependência de timezone do computador.
        date = datetime.fromtimestamp(timestamp, timezone(timedelta(hours=-3)))
        return date.strftime("%d/%m/%Y às %H:%M" if include_time else "%d/%m/%Y")

    @app.context_processor
    def shared_context():
        return {"current_year": datetime.now().year}

    @app.after_request
    def response_headers(response):
        # Evita reexibir páginas privadas pelo cache depois de sair.
        response.headers["Cache-Control"] = "no-store, private"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; font-src 'self'; object-src 'none'; "
            "base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
        )
        return response

    @app.errorhandler(400)
    def bad_request(error):
        return render_template(
            "error.html", code=400, heading="Vamos tentar de novo?",
            message="Este formulário expirou ou é inválido. Recarregue a página e tente novamente.",
        ), 400

    @app.errorhandler(404)
    def not_found(error):
        return render_template(
            "error.html", code=404, heading="Este caminho ainda não existe.",
            message="Volte ao início para continuar sua jornada.",
        ), 404

    @app.errorhandler(413)
    def too_large(error):
        return render_template(
            "error.html", code=413, heading="Há informação demais por aqui.",
            message="Confira o tamanho dos campos e envie o formulário novamente.",
        ), 413

    return app

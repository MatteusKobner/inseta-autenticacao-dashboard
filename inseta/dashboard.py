from flask import Blueprint, g, redirect, render_template, url_for

from .auth import login_required

bp = Blueprint("dashboard", __name__)


@bp.get("/")
def home():
    return redirect(url_for("dashboard.index") if g.user else url_for("auth.login"))


@bp.get("/dashboard")
@login_required
def index():
    return render_template("dashboard.html", active_page="dashboard")


@bp.get("/conta")
@login_required
def account():
    return render_template("account.html", active_page="account")

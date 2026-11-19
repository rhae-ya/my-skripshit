"""
Blueprint: Auth
================
Menangani Login, Logout, dan Session.
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user

from app.auth.forms import LoginForm
from app.models import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    # Kalau sudah login, tidak perlu login lagi
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = LoginForm()

    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()

        if user and user.check_password(form.password.data):
            login_user(user, remember=True)
            flash(f"Selamat datang, {user.nama}!", "success")

            # Redirect ke halaman yang diminta sebelumnya (kalau ada), atau ke dashboard
            next_page = request.args.get("next")
            return redirect(next_page or url_for("dashboard.index"))

        flash("Username atau password salah.", "error")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Kamu berhasil logout.", "info")
    return redirect(url_for("auth.login"))

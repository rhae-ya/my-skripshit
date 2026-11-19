"""
Blueprint: Main
================
Blueprint sementara untuk Tahap 1 (Setup Project).
Halaman ini akan digantikan dashboard sesungguhnya pada Tahap 6.
"""

from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
@login_required
def index():
    """Root selalu diarahkan ke Dashboard."""
    return redirect(url_for("dashboard.index"))


@main_bp.route("/progress")
@login_required
def progress():
    """Halaman checklist progres pengerjaan skripsi (bukan bagian dari sistem UMKM)."""
    checklist = [
        {"nama": "Flask App Factory", "status": True},
        {"nama": "Struktur Folder Profesional", "status": True},
        {"nama": "Config Environment (.env)", "status": True},
        {"nama": "Database MySQL & SQLAlchemy", "status": True},
        {"nama": "Autentikasi (Login/Logout)", "status": True},
        {"nama": "Dashboard", "status": True},
        {"nama": "CRUD Master Data", "status": True},
        {"nama": "Import Dataset", "status": True},
        {"nama": "Machine Learning (Random Forest)", "status": True},
        {"nama": "Prediksi Penjualan", "status": True},
        {"nama": "Evaluasi Model (grafik lengkap)", "status": True},
        {"nama": "Kebutuhan Bahan Baku & Rekomendasi Beli", "status": True},
        {"nama": "Waste", "status": True},
        {"nama": "Laporan PDF", "status": True},
        {"nama": "Finishing UI", "status": True},
    ]
    return render_template("progress.html", checklist=checklist)


@main_bp.route("/health")
def health():
    """Endpoint sederhana untuk cek server hidup (berguna untuk testing)."""
    return {"status": "ok", "message": "Server Flask berjalan dengan baik"}

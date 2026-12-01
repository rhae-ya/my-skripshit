"""
Application Factory
====================
Menggunakan pola "Application Factory" agar aplikasi mudah dikembangkan
secara bertahap (Database, Login, Blueprint lain) tanpa circular import.

CATATAN TAHAP PENGERJAAN:
- Tahap 1-2 (SEKARANG): Setup Flask + struktur folder. Extension database,
  login, dan form BELUM diaktifkan supaya project ini tetap bisa langsung
  dijalankan tanpa error walau MySQL belum di-setup.
- Tahap 3-5 (berikutnya): db (SQLAlchemy), login_manager (Flask-Login), dan
  csrf (Flask-WTF) akan diaktifkan di sini begitu modelnya sudah dibuat.
"""

import os
from flask import Flask

from config import config_map
from app.extensions import db, migrate, login_manager, csrf


def create_app(config_name=None):
    """Factory untuk membuat instance aplikasi Flask."""

    app = Flask(__name__)

    config_name = config_name or os.environ.get("FLASK_ENV", "default")
    app.config.from_object(config_map.get(config_name, config_map["default"]))

    # Pastikan folder penting selalu ada saat aplikasi start
    for folder_key in ("UPLOAD_FOLDER", "DATASET_FOLDER", "REPORT_FOLDER", "ML_MODEL_FOLDER"):
        folder_path = app.config.get(folder_key)
        if folder_path:
            os.makedirs(folder_path, exist_ok=True)

    # --------------------------------------------------------
    # Inisialisasi Extension
    # --------------------------------------------------------
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Import semua model supaya terdaftar ke SQLAlchemy metadata
    # (WAJIB sebelum `flask db migrate` dijalankan agar tabel terdeteksi)
    with app.app_context():
        from app import models  # noqa: F401

    # --------------------------------------------------------
    # Registrasi Blueprint
    # --------------------------------------------------------
    from app.routes.main import main_bp
    from app.auth.routes import auth_bp
    from app.dashboard.routes import dashboard_bp
    from app.master import master_bp
    from app.training.routes import training_bp
    from app.prediction.routes import prediction_bp
    from app.rencana.routes import rencana_bp
    from app.waste.routes import waste_bp
    from app.reports.routes import reports_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(dashboard_bp, url_prefix="/dashboard")
    app.register_blueprint(master_bp, url_prefix="/master")
    app.register_blueprint(training_bp, url_prefix="/training")
    app.register_blueprint(prediction_bp, url_prefix="/prediction")
    app.register_blueprint(rencana_bp, url_prefix="/rencana-belanja")
    app.register_blueprint(waste_bp, url_prefix="/waste")
    app.register_blueprint(reports_bp, url_prefix="/reports")

    # Filter template untuk satuan bahan baku & format angka (1.000 / 0,5)
    from app.services.satuan_service import label_satuan, format_angka, label_satuan_resep, keterangan_konversi
    app.jinja_env.filters["label_satuan"] = label_satuan
    app.jinja_env.filters["angka"] = format_angka
    app.jinja_env.filters["satuan_resep_label"] = label_satuan_resep
    app.jinja_env.filters["ket_konversi"] = keterangan_konversi

    return app

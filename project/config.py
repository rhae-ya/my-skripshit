"""
Konfigurasi Aplikasi
=====================
Semua konfigurasi diambil dari environment variable (.env) agar
project tidak menyimpan kredensial secara hardcode di source code.

Database default menggunakan MySQL (sesuai requirement skripsi).
Jika MySQL belum tersedia di komputer kamu saat development,
kamu bisa sementara memakai SQLite dengan mengubah DATABASE_URL
di file .env menjadi: sqlite:///dev.db
"""

import os
from datetime import timedelta

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    # ------------------------------------------------------------
    # Umum
    # ------------------------------------------------------------
    SECRET_KEY = os.environ.get("SECRET_KEY", "ubah-secret-key-ini-di-production")
    DEBUG = os.environ.get("FLASK_DEBUG", "1") == "1"

    # ------------------------------------------------------------
    # Database (MySQL via PyMySQL sebagai driver)
    # Format: mysql+pymysql://user:password@host:port/nama_database
    # ------------------------------------------------------------
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_PORT = os.environ.get("DB_PORT", "3306")
    DB_NAME = os.environ.get("DB_NAME", "db_prediksi_jus")

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ------------------------------------------------------------
    # Upload & Dataset
    # ------------------------------------------------------------
    UPLOAD_FOLDER = os.path.join(basedir, "app", "uploads")
    DATASET_FOLDER = os.path.join(basedir, "app", "dataset")
    REPORT_FOLDER = os.path.join(basedir, "app", "reports")
    ALLOWED_EXTENSIONS = {"csv", "xlsx", "xls"}
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # maksimal upload 16MB

    # ------------------------------------------------------------
    # Session & Login
    # ------------------------------------------------------------
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_DURATION = timedelta(days=7)

    # ------------------------------------------------------------
    # Machine Learning
    # ------------------------------------------------------------
    ML_MODEL_FOLDER = os.path.join(basedir, "app", "machine_learning", "saved_models")


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}

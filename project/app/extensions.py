"""
Extension Flask
=================
Objek extension (db, migrate, login_manager, csrf) dipisah dari
app/__init__.py supaya model-model di app/models/ bisa import `db`
tanpa menyebabkan circular import dengan app factory (create_app).
"""

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_wtf import CSRFProtect

db = SQLAlchemy()
migrate = Migrate()
csrf = CSRFProtect()

login_manager = LoginManager()
login_manager.login_view = "auth.login"          # redirect ke sini kalau belum login
login_manager.login_message = "Silakan login terlebih dahulu."
login_manager.login_message_category = "info"

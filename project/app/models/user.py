from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db, login_manager


class User(UserMixin, db.Model):
    """Tabel users - menyimpan akun Admin dan Owner."""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)  # disimpan dalam bentuk hash
    role = db.Column(db.Enum("admin", "owner", name="role_enum"), nullable=False, default="admin")

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def set_password(self, raw_password):
        """Hash password sebelum disimpan ke database (tidak pernah simpan plain text)."""
        self.password = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        """Cek password saat login, dibandingkan dengan hash yang tersimpan."""
        return check_password_hash(self.password, raw_password)

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"


@login_manager.user_loader
def load_user(user_id):
    """Dipanggil Flask-Login di setiap request untuk memuat ulang user dari session."""
    return User.query.get(int(user_id))

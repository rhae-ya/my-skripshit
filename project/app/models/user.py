from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db, login_manager


PEMILIK = "pemilik"
KARYAWAN = "karyawan"
PILIHAN_PERAN = [(KARYAWAN, "Karyawan"), (PEMILIK, "Pemilik")]


class User(UserMixin, db.Model):
    """Tabel users - akun untuk login ke aplikasi.

    Dua peran:
    - pemilik  : bisa membuka semua menu (data master, akun, Sudah Dibeli, parameter model, hapus massal).
    - karyawan : hanya menjalankan fitur operasional (catat penjualan, buah dibuang, rencana belanja,
                 latih ulang dengan parameter bawaan, prediksi, laporan).
    """
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)  # disimpan dalam bentuk hash
    role = db.Column(db.Enum(PEMILIK, KARYAWAN, name="role_enum"), nullable=False,
                     default=KARYAWAN, server_default=KARYAWAN)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def is_pemilik(self):
        return self.role == PEMILIK

    @property
    def label_peran(self):
        return dict(PILIHAN_PERAN).get(self.role, self.role)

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

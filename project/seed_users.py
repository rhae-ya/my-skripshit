"""
Seed Data - User
==================
Membuat 5 akun contoh supaya kamu bisa langsung coba login.
Aplikasi hanya punya satu jenis pengguna (pemilik), jadi semua akun punya akses yang sama.

Jalankan: python seed_users.py

Script ini aman dijalankan berkali-kali (idempotent) - user yang usernamenya
sudah ada tidak akan dibuat ulang/ditimpa.
"""

from app import create_app
from app.extensions import db
from app.models import User

app = create_app()

DUMMY_USERS = [
    {"nama": "Admin Utama", "username": "admin", "password": "admin123"},
    {"nama": "Budi Santoso", "username": "budi", "password": "budi123"},
    {"nama": "Citra Dewi", "username": "citra", "password": "citra123"},
    {"nama": "Owner Utama", "username": "owner", "password": "owner123"},
    {"nama": "Dian Pratama", "username": "dian", "password": "dian123"},
]

with app.app_context():
    for data in DUMMY_USERS:
        existing = User.query.filter_by(username=data["username"]).first()
        if existing:
            print(f"- Lewati, sudah ada: {data['username']}")
            continue

        user = User(nama=data["nama"], username=data["username"])
        user.set_password(data["password"])
        db.session.add(user)
        print(f"+ Ditambahkan: {data['username']} / {data['password']}")

    db.session.commit()
    print("\nSelesai! Silakan login dengan salah satu akun di atas.")

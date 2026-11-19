"""
Seed Data - User
==================
Membuat 5 akun dummy (Admin & Owner) supaya kamu bisa langsung coba login.

Jalankan: python seed_users.py

Script ini aman dijalankan berkali-kali (idempotent) - user yang usernamenya
sudah ada tidak akan dibuat ulang/ditimpa.
"""

from app import create_app
from app.extensions import db
from app.models import User

app = create_app()

DUMMY_USERS = [
    {"nama": "Admin Utama", "username": "admin", "password": "admin123", "role": "admin"},
    {"nama": "Budi Santoso", "username": "budi", "password": "budi123", "role": "admin"},
    {"nama": "Citra Dewi", "username": "citra", "password": "citra123", "role": "admin"},
    {"nama": "Owner Utama", "username": "owner", "password": "owner123", "role": "owner"},
    {"nama": "Dian Pratama", "username": "dian", "password": "dian123", "role": "owner"},
]

with app.app_context():
    for data in DUMMY_USERS:
        existing = User.query.filter_by(username=data["username"]).first()
        if existing:
            print(f"- Lewati, sudah ada: {data['username']}")
            continue

        user = User(nama=data["nama"], username=data["username"], role=data["role"])
        user.set_password(data["password"])
        db.session.add(user)
        print(f"+ Ditambahkan: {data['username']} / {data['password']} ({data['role']})")

    db.session.commit()
    print("\nSelesai! Silakan login dengan salah satu akun di atas.")

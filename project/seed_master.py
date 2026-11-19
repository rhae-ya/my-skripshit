"""
Seed Data - Produk Jus & Bahan Baku
======================================
Jalankan: python seed_master.py

Idempotent - aman dijalankan berkali-kali, data yang sudah ada tidak ditimpa.
"""

from app import create_app
from app.extensions import db
from app.models import Product, RawMaterial

app = create_app()

PRODUCTS = [
    {"nama_jus": "Jus Alpukat", "harga": 15000},
    {"nama_jus": "Jus Mangga", "harga": 13000},
    {"nama_jus": "Jus Jeruk", "harga": 10000},
    {"nama_jus": "Jus Strawberry", "harga": 16000},
    {"nama_jus": "Jus Semangka", "harga": 10000},
]

RAW_MATERIALS = [
    {"nama_buah": "Mangga", "satuan": "gram", "harga": 25, "stok_saat_ini": 20000, "minimal_stok": 5000, "masa_simpan_hari": 5},
    {"nama_buah": "Jeruk", "satuan": "gram", "harga": 20, "stok_saat_ini": 15000, "minimal_stok": 5000, "masa_simpan_hari": 10},
    {"nama_buah": "Alpukat", "satuan": "gram", "harga": 30, "stok_saat_ini": 18000, "minimal_stok": 5000, "masa_simpan_hari": 4},
    {"nama_buah": "Semangka", "satuan": "gram", "harga": 15, "stok_saat_ini": 25000, "minimal_stok": 5000, "masa_simpan_hari": 6},
    {"nama_buah": "Strawberry", "satuan": "gram", "harga": 40, "stok_saat_ini": 8000, "minimal_stok": 3000, "masa_simpan_hari": 3},
]

with app.app_context():
    for data in PRODUCTS:
        if Product.query.filter_by(nama_jus=data["nama_jus"]).first():
            print(f"- Lewati, sudah ada: {data['nama_jus']}")
            continue
        db.session.add(Product(nama_jus=data["nama_jus"], harga=data["harga"], status=True))
        print(f"+ Produk ditambahkan: {data['nama_jus']}")

    for data in RAW_MATERIALS:
        if RawMaterial.query.filter_by(nama_buah=data["nama_buah"]).first():
            print(f"- Lewati, sudah ada: {data['nama_buah']}")
            continue
        db.session.add(RawMaterial(**data))
        print(f"+ Bahan baku ditambahkan: {data['nama_buah']}")

    db.session.commit()
    print("\nSelesai!")

"""
Seed Data - Data Penjualan (dummy)
=====================================
Jalankan: python seed_sales.py

Membuat data penjualan dummy (200 hari terakhir x jumlah produk yang ada)
supaya Random Forest (Tahap 9) punya cukup data historis untuk ditraining.
Dengan 5 produk dari seed_master.py, ini menghasilkan sekitar 1000 baris,
sesuai kebutuhan skripsi.

Pola yang disimulasikan (biar tidak random murni / lebih realistis):
- Akhir pekan (Sabtu/Minggu) cenderung lebih ramai
- Jus Semangka & Jus Jeruk lebih laku di musim panas (Apr-Sep)

Aman dijalankan berkali-kali - kombinasi tanggal+produk yang sudah ada
akan dilewati (tidak dobel).
"""

import random
from datetime import date, timedelta

from app import create_app
from app.extensions import db
from app.models import Product, Sale

app = create_app()

random.seed(42)  # supaya hasilnya konsisten tiap kali dijalankan ulang

# Rentang penjualan harian dasar per produk (rata-rata sebelum dimodifikasi pola musim/weekend)
BASE_RANGE = {
    "Jus Mangga": (25, 45),
    "Jus Alpukat": (20, 40),
    "Jus Jeruk": (30, 55),
    "Jus Strawberry": (10, 25),
    "Jus Semangka": (20, 50),
}

JUMLAH_HARI = 200  # 200 hari terakhir -> x 5 produk = ~1000 baris


def generate_jumlah(nama_produk, tanggal):
    lo, hi = BASE_RANGE.get(nama_produk, (15, 35))
    jumlah = random.randint(lo, hi)

    if tanggal.weekday() in (5, 6):  # Sabtu(5), Minggu(6)
        jumlah = int(jumlah * random.uniform(1.2, 1.5))

    if nama_produk in ("Jus Semangka", "Jus Jeruk") and tanggal.month in (4, 5, 6, 7, 8, 9):
        jumlah = int(jumlah * random.uniform(1.1, 1.3))

    return max(jumlah, 0)


with app.app_context():
    produk_list = Product.query.all()

    if not produk_list:
        print("Belum ada data Produk Jus. Jalankan dulu: python seed_master.py")
    else:
        today = date.today()
        total_ditambahkan = 0
        total_dilewati = 0

        for i in range(JUMLAH_HARI):
            tanggal = today - timedelta(days=JUMLAH_HARI - i)

            for produk in produk_list:
                sudah_ada = Sale.query.filter_by(tanggal=tanggal, product_id=produk.id).first()
                if sudah_ada:
                    total_dilewati += 1
                    continue

                jumlah = generate_jumlah(produk.nama_jus, tanggal)
                db.session.add(Sale(tanggal=tanggal, product_id=produk.id, jumlah_terjual=jumlah))
                total_ditambahkan += 1

        db.session.commit()
        print(f"Selesai! {total_ditambahkan} data penjualan baru ditambahkan.")
        if total_dilewati:
            print(f"({total_dilewati} baris dilewati karena tanggal+produk sudah ada)")

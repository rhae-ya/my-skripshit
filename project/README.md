# Prediksi Kebutuhan Bahan Baku Jus Menggunakan Random Forest

Aplikasi skripsi untuk memprediksi kebutuhan bahan baku buah pada UMKM
Local Juice berdasarkan histori penjualan, guna mengurangi *waste*.

## Stack

| Komponen        | Teknologi                         |
|------------------|------------------------------------|
| Backend          | Python Flask                       |
| Machine Learning | Scikit-Learn (Random Forest Regressor) |
| Database         | MySQL                              |
| ORM              | SQLAlchemy (Flask-SQLAlchemy)      |
| Frontend         | HTML + Jinja2 + Tailwind CSS       |
| JavaScript       | Vanilla JS + Chart.js              |
| Export Laporan   | PDF (ReportLab)                    |
| Import Dataset   | CSV / Excel                        |
| Autentikasi      | Flask-Login                        |

## Struktur Folder

```
project/
├── app/
│   ├── auth/                # Modul login & autentikasi (Tahap 5)
│   ├── dashboard/            # Modul dashboard (Tahap 6)
│   ├── models/                # Model SQLAlchemy (Tahap 4)
│   ├── routes/                # Blueprint routing
│   ├── services/               # Business logic (kalkulasi kebutuhan bahan baku, dll)
│   ├── machine_learning/     # Kode Random Forest (terpisah dari route)
│   │   ├── train.py
│   │   ├── predict.py
│   │   ├── preprocessing.py
│   │   └── evaluation.py
│   ├── templates/              # Template Jinja2
│   ├── static/                  # CSS, JS
│   ├── uploads/                # File upload dataset dari user
│   ├── reports/                # Output laporan PDF
│   └── dataset/                # Dataset yang sudah divalidasi
├── config.py
├── app.py
├── requirements.txt
└── README.md
```

## Cara Menjalankan (Tahap 1)

```bash
# 1. Buat virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Salin file environment
cp .env.example .env

# 4. Jalankan aplikasi
python app.py
```

Buka browser ke **http://localhost:5000** — kamu akan melihat halaman
checklist progres pengerjaan (tanda setup berhasil).

Endpoint cek kesehatan server: `http://localhost:5000/health`

> **Catatan tentang MySQL:** di Tahap 1 ini, aplikasi BELUM terhubung ke
> database sama sekali (sengaja), supaya kamu bisa memverifikasi dulu
> bahwa Flask-nya berjalan tanpa error sebelum kita menambahkan
> kompleksitas database di Tahap 3–4. Siapkan MySQL server (XAMPP/
> Laragon/MySQL Workbench) sebelum kita lanjut ke tahap tersebut.

## Roadmap Tahap Pengerjaan

- [x] **Tahap 1** — Setup project Flask
- [x] **Tahap 2** — Struktur folder
- [x] **Tahap 3** — Database MySQL
- [x] **Tahap 4** — Model SQLAlchemy
- [x] **Tahap 5** — Login
- [ ] **Tahap 6** — Dashboard
- [x] **Tahap 7** — CRUD Master Data
- [x] **Tahap 8** — Import Dataset
- [x] **Tahap 9** — Machine Learning Random Forest
- [x] **Tahap 10** — Prediksi
- [x] **Tahap 11** — Evaluasi Model
- [x] **Tahap 12** — Perhitungan kebutuhan bahan baku
- [x] **Tahap 13** — Waste
- [x] **Tahap 14** — Laporan PDF
- [x] **Tahap 15** — Finishing UI

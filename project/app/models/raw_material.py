from datetime import datetime
from app.extensions import db


class RawMaterial(db.Model):
    """Tabel raw_materials - daftar bahan baku buah (Mangga, Jeruk, dst)."""
    __tablename__ = "raw_materials"

    id = db.Column(db.Integer, primary_key=True)
    nama_buah = db.Column(db.String(100), nullable=False)
    satuan = db.Column(db.String(20), nullable=False)          # SATUAN STOK: gram, ml, kg, buah
    # Satuan resep (kosong = sama dengan satuan stok) + konversi dari satuan stok ke satuan resep,
    # mis. stok Kg, resep Buah, konversi_resep = 4 artinya 1 Kg = 4 Buah.
    satuan_resep = db.Column(db.String(20), nullable=True)
    konversi_resep = db.Column(db.Numeric(14, 4), nullable=True)
    harga = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    stok_saat_ini = db.Column(db.Numeric(14, 4), nullable=False, default=0)
    minimal_stok = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    masa_simpan_hari = db.Column(db.Integer, nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relasi
    recipe_details = db.relationship("RecipeDetail", backref="raw_material", cascade="all, delete-orphan")
    waste_records = db.relationship("Waste", backref="raw_material", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<RawMaterial {self.nama_buah}>"

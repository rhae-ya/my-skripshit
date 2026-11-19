from datetime import datetime
from app.extensions import db


class Waste(db.Model):
    """Tabel waste - pencatatan sisa/busuk/terpakai bahan baku untuk hitung persentase waste."""
    __tablename__ = "waste"

    id = db.Column(db.Integer, primary_key=True)
    raw_material_id = db.Column(db.Integer, db.ForeignKey("raw_materials.id"), nullable=False)
    tanggal = db.Column(db.Date, nullable=False)

    sisa_buah = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    buah_busuk = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    buah_terpakai = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    waste_percentage = db.Column(db.Numeric(6, 2), nullable=True)  # dihitung otomatis

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def hitung_waste(self):
        """Waste % = buah_busuk / (buah_busuk + buah_terpakai) * 100"""
        total = float(self.buah_busuk) + float(self.buah_terpakai)
        self.waste_percentage = round((float(self.buah_busuk) / total) * 100, 2) if total > 0 else 0
        return self.waste_percentage

    def __repr__(self):
        return f"<Waste {self.tanggal} raw_material_id={self.raw_material_id}>"

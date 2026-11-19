from datetime import datetime
from app.extensions import db


class Sale(db.Model):
    """Tabel sales - histori penjualan harian per produk. Ini dataset utama ML."""
    __tablename__ = "sales"

    id = db.Column(db.Integer, primary_key=True)
    tanggal = db.Column(db.Date, nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    jumlah_terjual = db.Column(db.Integer, nullable=False, default=0)
    # True kalau penjualan ini sudah mengurangi stok bahan baku. Data lama / hasil import
    # histori tidak mengurangi stok, jadi menghapus atau mengubahnya tidak boleh menambah stok.
    stok_terpotong = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Sale {self.tanggal} product_id={self.product_id} qty={self.jumlah_terjual}>"

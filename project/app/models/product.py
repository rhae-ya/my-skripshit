from datetime import datetime
from app.extensions import db


class Product(db.Model):
    """Tabel products - daftar produk jus (Jus Mangga, Jus Alpukat, dst)."""
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    nama_jus = db.Column(db.String(100), nullable=False)
    harga = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    status = db.Column(db.Boolean, default=True)  # True = aktif dijual

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relasi
    recipes = db.relationship("Recipe", backref="product", cascade="all, delete-orphan")
    sales = db.relationship("Sale", backref="product", cascade="all, delete-orphan")
    predictions = db.relationship("Prediction", backref="product", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Product {self.nama_jus}>"

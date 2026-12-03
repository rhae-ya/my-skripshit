from datetime import datetime
from app.extensions import db


class Recipe(db.Model):
    """
    Tabel recipes - header resep untuk 1 produk jus.
    Satu produk memiliki satu resep, satu resep memiliki banyak
    baris komposisi bahan baku (lihat RecipeDetail).
    """
    __tablename__ = "recipes"

    id = db.Column(db.Integer, primary_key=True)
    # unique: satu produk hanya boleh punya satu resep (isi bahannya tetap boleh banyak, lihat RecipeDetail)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, unique=True)
    keterangan = db.Column(db.String(255), nullable=True, default="Resep Standar")

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    details = db.relationship("RecipeDetail", backref="recipe", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Recipe product_id={self.product_id}>"


class RecipeDetail(db.Model):
    """
    Tabel recipe_details - baris komposisi bahan baku dalam satu resep.
    Inilah yang mewujudkan relasi many-to-many antara Product <-> RawMaterial.

    Contoh: Jus Mangga -> Mangga 250 gram, Gula 20 gram, Air 200 ml
    (masing-masing jadi 1 baris RecipeDetail).
    """
    __tablename__ = "recipe_details"

    id = db.Column(db.Integer, primary_key=True)
    recipe_id = db.Column(db.Integer, db.ForeignKey("recipes.id"), nullable=False)
    raw_material_id = db.Column(db.Integer, db.ForeignKey("raw_materials.id"), nullable=False)
    jumlah_dibutuhkan = db.Column(db.Numeric(12, 3), nullable=False)  # per 1 cup/produk
    satuan = db.Column(db.String(20), nullable=False)                # gram, ml, dst

    def __repr__(self):
        return f"<RecipeDetail recipe_id={self.recipe_id} bahan_id={self.raw_material_id}>"

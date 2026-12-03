"""Kunci relasi Produk-Resep 1:1 (recipes.product_id UNIQUE)

Satu produk hanya boleh punya satu resep. Isi resepnya tetap boleh banyak bahan
(tabel recipe_details), misalnya Buah Potong yang berisi beberapa buah.

Kalau ternyata sudah ada produk yang punya lebih dari satu resep, migrasi berhenti
dan menyebutkan produknya, supaya tidak ada resep yang terhapus tanpa sepengetahuan.

Revision ID: f6c2d8a4b1e7
Revises: e4b7a1c9d3f2
Create Date: 2026-12-04 11:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = "f6c2d8a4b1e7"
down_revision = "e4b7a1c9d3f2"
branch_labels = None
depends_on = None

NAMA = "uq_recipes_product_id"


def upgrade():
    dobel = op.get_bind().execute(sa.text(
        "SELECT r.product_id, COUNT(*) FROM recipes r GROUP BY r.product_id HAVING COUNT(*) > 1"
    )).fetchall()
    if dobel:
        daftar = ", ".join(f"product_id {pid} ({n} resep)" for pid, n in dobel)
        raise RuntimeError(
            "Ada produk yang punya lebih dari satu resep: " + daftar
            + ". Hapus resep yang dobel lewat menu Resep, lalu jalankan flask db upgrade lagi."
        )
    with op.batch_alter_table("recipes") as batch:
        batch.create_unique_constraint(NAMA, ["product_id"])


def downgrade():
    with op.batch_alter_table("recipes") as batch:
        batch.drop_constraint(NAMA, type_="unique")

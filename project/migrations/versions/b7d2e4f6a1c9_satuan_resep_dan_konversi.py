"""satuan resep dan konversi bahan baku

Menambah kolom satuan_resep & konversi_resep pada raw_materials (keduanya boleh
kosong, jadi data lama tidak berubah: satuan resep kosong = sama dengan satuan stok).
Kolom stok_saat_ini diperlebar ke 4 desimal supaya pengurangan stok hasil konversi
(mis. 1 buah = 0,25 Kg) tidak terpotong; nilai stok yang sudah tersimpan tidak berubah.

Revision ID: b7d2e4f6a1c9
Revises: a3f1c2b9e7d4
Create Date: 2026-11-19 10:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = "b7d2e4f6a1c9"
down_revision = "a3f1c2b9e7d4"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("raw_materials") as batch:
        batch.add_column(sa.Column("satuan_resep", sa.String(length=20), nullable=True))
        batch.add_column(sa.Column("konversi_resep", sa.Numeric(precision=14, scale=4), nullable=True))
        batch.alter_column(
            "stok_saat_ini",
            existing_type=sa.Numeric(precision=12, scale=2),
            type_=sa.Numeric(precision=14, scale=4),
            existing_nullable=False,
        )


    # Penanda penjualan yang sudah mengurangi stok; data lama = False (tidak pernah mengurangi stok)
    with op.batch_alter_table("sales") as batch:
        batch.add_column(sa.Column("stok_terpotong", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade():
    with op.batch_alter_table("sales") as batch:
        batch.drop_column("stok_terpotong")
    with op.batch_alter_table("raw_materials") as batch:
        batch.alter_column(
            "stok_saat_ini",
            existing_type=sa.Numeric(precision=14, scale=4),
            type_=sa.Numeric(precision=12, scale=2),
            existing_nullable=False,
        )
        batch.drop_column("konversi_resep")
        batch.drop_column("satuan_resep")

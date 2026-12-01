"""Catat pembelian dari rencana belanja + penanda stok pada waste

- rencana_belanja.dibeli_pada          : kapan pemilik menekan "Sudah Dibeli" (kosong = belum)
- rencana_belanja_detail.jumlah_dibeli  : jumlah yang benar-benar dibeli (satuan stok)
- waste.stok_terpotong                  : True kalau catatan buah dibuang ini sudah mengurangi stok.
                                          Data lama = False, jadi mengubah/menghapusnya tidak mengubah stok.

Revision ID: d9f3b6c2a8e5
Revises: c5e8a2d4f7b1
Create Date: 2026-12-01 14:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = "d9f3b6c2a8e5"
down_revision = "c5e8a2d4f7b1"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("rencana_belanja") as batch:
        batch.add_column(sa.Column("dibeli_pada", sa.DateTime(), nullable=True))

    with op.batch_alter_table("rencana_belanja_detail") as batch:
        batch.add_column(sa.Column("jumlah_dibeli", sa.Numeric(precision=14, scale=4), nullable=True))

    with op.batch_alter_table("waste") as batch:
        batch.add_column(sa.Column("stok_terpotong", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade():
    with op.batch_alter_table("waste") as batch:
        batch.drop_column("stok_terpotong")
    with op.batch_alter_table("rencana_belanja_detail") as batch:
        batch.drop_column("jumlah_dibeli")
    with op.batch_alter_table("rencana_belanja") as batch:
        batch.drop_column("dibeli_pada")

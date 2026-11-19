"""Tambah tabel import_history (riwayat import data penjualan)

Revision ID: a3f1c2b9e7d4
Revises: d8c1786459a2
Create Date: 2026-11-18 10:00:00.000000

Migrasi ini hanya MENAMBAH tabel baru; tabel yang sudah ada tidak diubah.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a3f1c2b9e7d4'
down_revision = 'd8c1786459a2'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('import_history',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('nama_file', sa.String(length=255), nullable=False),
        sa.Column('waktu_import', sa.DateTime(), nullable=False),
        sa.Column('jumlah_berhasil', sa.Integer(), nullable=False),
        sa.Column('jumlah_gagal', sa.Integer(), nullable=False),
        sa.Column('jumlah_duplikat', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade():
    op.drop_table('import_history')

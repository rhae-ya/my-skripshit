"""Tambah tabel rencana_belanja dan rencana_belanja_detail

Revision ID: c5e8a2d4f7b1
Revises: b7d2e4f6a1c9
Create Date: 2026-12-01 10:00:00.000000

Migrasi ini hanya MENAMBAH tabel baru; tabel yang sudah ada tidak diubah.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c5e8a2d4f7b1'
down_revision = 'b7d2e4f6a1c9'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('rencana_belanja',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('dibuat_pada', sa.DateTime(), nullable=False),
        sa.Column('tanggal_mulai', sa.Date(), nullable=False),
        sa.Column('tanggal_selesai', sa.Date(), nullable=False),
        sa.Column('periode_hari', sa.Integer(), nullable=False),
        sa.Column('jumlah_hari_buka', sa.Integer(), nullable=False),
        sa.Column('model_training_id', sa.Integer(), nullable=True),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('rincian_produk', sa.Text(), nullable=True),
        sa.Column('peringatan', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['model_training_id'], ['model_training.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_table('rencana_belanja_detail',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('rencana_id', sa.Integer(), nullable=False),
        sa.Column('raw_material_id', sa.Integer(), nullable=True),
        sa.Column('nama_buah', sa.String(length=100), nullable=False),
        sa.Column('satuan', sa.String(length=20), nullable=False),
        sa.Column('kebutuhan', sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column('stok', sa.Numeric(precision=14, scale=4), nullable=False),
        sa.Column('beli', sa.Numeric(precision=14, scale=4), nullable=True),
        sa.Column('dihitung_sampai', sa.Date(), nullable=False),
        sa.Column('beli_lagi_tanggal', sa.Date(), nullable=True),
        sa.Column('catatan', sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(['rencana_id'], ['rencana_belanja.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['raw_material_id'], ['raw_materials.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade():
    op.drop_table('rencana_belanja_detail')
    op.drop_table('rencana_belanja')

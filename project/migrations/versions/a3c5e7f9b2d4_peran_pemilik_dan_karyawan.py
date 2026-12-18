"""Dua peran pengguna: pemilik dan karyawan (users.role)

- Akun yang sudah ada otomatis menjadi 'pemilik', supaya tidak ada yang kehilangan akses.
- Akun baru bawaannya 'karyawan'; peran dipilih di menu Akun.

Revision ID: a3c5e7f9b2d4
Revises: f6c2d8a4b1e7
Create Date: 2026-12-18 17:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = "a3c5e7f9b2d4"
down_revision = "f6c2d8a4b1e7"
branch_labels = None
depends_on = None

PERAN = sa.Enum("pemilik", "karyawan", name="role_enum")


def upgrade():
    # server_default 'pemilik' mengisi semua baris lama, lalu bawaan diganti 'karyawan' untuk akun baru
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("role", PERAN, nullable=False, server_default="pemilik"))
    with op.batch_alter_table("users") as batch:
        batch.alter_column("role", existing_type=PERAN, existing_nullable=False, server_default="karyawan")


def downgrade():
    with op.batch_alter_table("users") as batch:
        batch.drop_column("role")

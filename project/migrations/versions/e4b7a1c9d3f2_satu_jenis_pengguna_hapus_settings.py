"""Satu jenis pengguna (pemilik) + hapus tabel settings yang tidak dipakai

- users.role  : dihapus. Aplikasi hanya punya satu jenis pengguna, semua akun bisa membuka semua menu.
- settings    : dihapus. Tabel ini tidak pernah dipakai oleh kode aplikasi.

Revision ID: e4b7a1c9d3f2
Revises: d9f3b6c2a8e5
Create Date: 2026-12-04 10:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = "e4b7a1c9d3f2"
down_revision = "d9f3b6c2a8e5"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users") as batch:
        batch.drop_column("role")
    op.drop_table("settings")


def downgrade():
    op.create_table(
        "settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("key", sa.String(length=100), nullable=False),
        sa.Column("value", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("key"),
    )
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("role", sa.Enum("admin", "owner", name="role_enum"), nullable=False,
                                   server_default="admin"))

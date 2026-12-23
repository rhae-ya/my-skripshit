from decimal import Decimal

from flask_wtf import FlaskForm
from wtforms import StringField, DecimalField, IntegerField, BooleanField, SelectField, PasswordField, SubmitField
from wtforms.fields import DateField
from wtforms.validators import DataRequired, InputRequired, NumberRange, Length, Optional

from app.models.user import PILIHAN_PERAN, KARYAWAN
from app.services.satuan_service import SATUAN_CHOICES

# Catatan validasi angka:
# - InputRequired (bukan DataRequired) untuk kolom yang boleh bernilai 0, karena DataRequired menganggap 0 = kosong.
# - Batas desimal ditulis sebagai Decimal, karena Decimal("0.001") < 0.001 (float) bernilai True dan
#   membuat nilai batas itu sendiri ikut ditolak.


class ProductForm(FlaskForm):
    nama_jus = StringField("Nama Jus", validators=[DataRequired(message="Nama jus wajib diisi"),
                                                   Length(max=100, message="Nama jus maksimal 100 karakter")])
    harga = DecimalField("Harga (Rp)", validators=[InputRequired(message="Harga wajib diisi"),
                                                   NumberRange(min=0, message="Harga tidak boleh negatif")], places=2)
    status = BooleanField("Aktif Dijual", default=True)
    submit = SubmitField("Simpan")


class RawMaterialForm(FlaskForm):
    nama_buah = StringField("Nama Bahan Baku", validators=[DataRequired(message="Nama bahan baku wajib diisi"),
                                                           Length(max=100, message="Nama bahan baku maksimal 100 karakter")])
    # Pilihan diisi di route (pilihan_satuan) supaya satuan lama di luar daftar tetap bisa dipertahankan
    satuan = SelectField("Satuan Stok", choices=SATUAN_CHOICES, validators=[DataRequired(message="Satuan stok wajib dipilih")])
    # Satuan untuk resep; kosong = sama dengan satuan stok
    satuan_resep = SelectField("Satuan Resep", choices=SATUAN_CHOICES, validators=[Optional()])
    # 1 satuan stok = ... satuan resep (hanya perlu bila kedua satuan berbeda dan bukan Kg<->Gram)
    konversi_resep = DecimalField(
        "Konversi", validators=[Optional(), NumberRange(min=Decimal("0.0001"), message="Konversi harus lebih dari 0")], places=4,
    )
    harga = DecimalField("Harga per Satuan (Rp)", validators=[InputRequired(message="Harga wajib diisi"),
                                                              NumberRange(min=0, message="Harga tidak boleh negatif")], places=2)
    stok_saat_ini = DecimalField("Stok Saat Ini", validators=[InputRequired(message="Stok wajib diisi"),
                                                              NumberRange(min=0, message="Stok tidak boleh negatif")], places=2)
    minimal_stok = DecimalField("Minimal Stok", validators=[InputRequired(message="Minimal stok wajib diisi"),
                                                            NumberRange(min=0, message="Minimal stok tidak boleh negatif")], places=2)
    masa_simpan_hari = IntegerField("Masa Simpan (hari)", validators=[Optional(), NumberRange(min=0, message="Masa simpan tidak boleh negatif")])
    submit = SubmitField("Simpan")


class RecipeDetailForm(FlaskForm):
    """Form untuk menambah 1 baris komposisi bahan baku ke resep produk."""
    raw_material_id = SelectField("Bahan Baku", coerce=int, validators=[DataRequired(message="Pilih bahan baku")])
    jumlah_dibutuhkan = DecimalField(
        "Jumlah Dibutuhkan (per 1 produk)",
        validators=[InputRequired(message="Jumlah wajib diisi"),
                    NumberRange(min=Decimal("0.001"), message="Jumlah harus lebih dari 0")],
        places=3,
    )
    # Satuan takaran per 1 produk (dipilih per bahan: mis. Semangka 200 Gram, Pisang 1 Buah)
    satuan = SelectField("Satuan", choices=SATUAN_CHOICES, validators=[DataRequired(message="Pilih satuan takaran")])
    submit = SubmitField("Tambah ke Resep")


class RecipeJumlahForm(FlaskForm):
    """Ubah jumlah kebutuhan 1 baris bahan yang sudah ada di resep."""
    jumlah_dibutuhkan = DecimalField(
        "Jumlah", validators=[InputRequired(message="Jumlah wajib diisi"),
                              NumberRange(min=Decimal("0.001"), message="Jumlah harus lebih dari 0")],
        places=3,
    )
    satuan = SelectField("Satuan", choices=SATUAN_CHOICES, validators=[DataRequired(message="Pilih satuan takaran")])


class SaleForm(FlaskForm):
    tanggal = DateField("Tanggal", validators=[DataRequired(message="Tanggal wajib diisi")], format="%Y-%m-%d")
    product_id = SelectField("Produk", coerce=int, validators=[DataRequired(message="Pilih produk")])
    jumlah_terjual = IntegerField("Jumlah Terjual", validators=[InputRequired(message="Jumlah terjual wajib diisi"),
                                                                NumberRange(min=1, message="Jumlah terjual minimal 1")])
    submit = SubmitField("Simpan")


class UserForm(FlaskForm):
    nama = StringField("Nama", validators=[DataRequired(message="Nama wajib diisi"),
                                           Length(max=100, message="Nama maksimal 100 karakter")])
    username = StringField("Username", validators=[DataRequired(message="Username wajib diisi"),
                                                   Length(min=3, max=50, message="Username harus 3 sampai 50 karakter")])
    # Optional supaya form yang sama bisa dipakai untuk edit (kosongkan = password tidak berubah).
    # Validasi "wajib diisi saat tambah user baru" dilakukan manual di route.
    password = PasswordField("Password", validators=[Optional(), Length(min=6, message="Minimal 6 karakter")])
    role = SelectField("Peran", choices=PILIHAN_PERAN, default=KARYAWAN,
                       validators=[DataRequired(message="Pilih peran akun")])
    submit = SubmitField("Simpan")

"""
Export Data Penjualan (halaman Data Penjualan)
================================================
Unduh transaksi dalam Excel / CSV / PDF untuk periode: seluruh data, tahun, bulan,
minggu, atau rentang tanggal. Fitur ini terpisah dari Import.
"""

from flask import request, jsonify, flash, redirect, url_for, send_file
from flask_login import login_required

from app.master import master_bp
from app.services import sales_period_service as periode
from app.services import sales_export_service as export_svc


def _gagal(pesan, status):
    """Respon error: JSON untuk permintaan dari JavaScript (fetch), flash+redirect untuk akses biasa."""
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify({"message": pesan}), status
    flash(pesan, "error")
    return redirect(url_for("master.penjualan_list"))


@master_bp.route("/penjualan/export")
@login_required
def penjualan_export():
    fmt = (request.args.get("format") or "").lower()
    if fmt not in export_svc.FORMAT_DIDUKUNG:
        return _gagal("Format export tidak dikenal. Pilih Excel, CSV, atau PDF.", 400)

    try:
        p = periode.resolve_periode(request.args)
    except ValueError as e:
        return _gagal(str(e), 400)

    transaksi = periode.transaksi_periode(p["awal"], p["akhir"])   # None/None = seluruh data

    if not transaksi:
        return _gagal(f"Tidak ada transaksi pada periode {p['label']}.", 404)

    buf = export_svc.BUILDER[fmt](transaksi, p)
    return send_file(
        buf,
        mimetype=export_svc.FORMAT_DIDUKUNG[fmt],
        as_attachment=True,
        download_name=export_svc.nama_file(p["slug"], fmt),
    )

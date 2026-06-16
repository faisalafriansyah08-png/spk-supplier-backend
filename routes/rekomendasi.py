import psycopg2.extras
from flask import Blueprint
from db.connection import get_db
from db.response import ok, err

rekomendasi_bp = Blueprint("rekomendasi", __name__)


@rekomendasi_bp.route("/rekomendasi", methods=["GET"])
def rekomendasi():
    conn = get_db()
    cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    try:

        # ── LANGKAH 1: Ambil kriteria aktif saja ──────────────────────────
        cur.execute("""
            SELECT * FROM tabel_kriteria
            WHERE is_aktif = TRUE
            ORDER BY kode_kriteria
        """)
        kriteria_list = cur.fetchall()

        if not kriteria_list:
            return err("Tidak ada kriteria aktif. Aktifkan minimal 1 kriteria.")
        total_bobot_aktif = sum(float(k["bobot"]) for k in kriteria_list)
        if total_bobot_aktif == 0:
            return err("Total bobot kriteria aktif = 0. Atur bobot terlebih dahulu.")

        for k in kriteria_list:
            k["bobot_norm"] = float(k["bobot"]) / float(total_bobot_aktif)

        aktif_ids    = [k["id"] for k in kriteria_list]
        placeholders = ",".join(["%s"] * len(aktif_ids))

        cur.execute(f"""
            SELECT s.id AS supplier_id, s.nama_supplier, n.kriteria_id, n.nilai
            FROM tabel_supplier s
            JOIN tabel_nilai n ON n.supplier_id = s.id
            WHERE n.kriteria_id IN ({placeholders})
            ORDER BY s.id, n.kriteria_id
        """, aktif_ids)
        raw_rows = cur.fetchall()

        if not raw_rows:
            return err("Belum ada data nilai supplier untuk kriteria aktif")

        matriks  = {}
        nama_map = {}
        for row in raw_rows:
            sid, kid = row["supplier_id"], row["kriteria_id"]
            if sid not in matriks:
                matriks[sid]  = {}
                nama_map[sid] = row["nama_supplier"]
            matriks[sid][kid] = row["nilai"]

        supplier_ids = list(matriks.keys())

        R = {sid: {} for sid in supplier_ids}

        for k in kriteria_list:
            kid   = k["id"]
            jenis = k["jenis"]
            vals  = [matriks[sid][kid] for sid in supplier_ids if kid in matriks[sid]]
            if not vals:
                continue
            max_val = max(vals)
            min_val = min(vals)

            for sid in supplier_ids:
                x_ij = matriks[sid].get(kid, 0)
                if jenis == "benefit":
                    R[sid][kid] = x_ij / max_val if max_val != 0 else 0
                else:  # cost
                    R[sid][kid] = min_val / x_ij if x_ij != 0 else 0

        hasil = []

        for sid in supplier_ids:
            V_i    = 0.0
            detail = []

            for k in kriteria_list:
                kid        = k["id"]
                W_j        = float(k["bobot_norm"])  
                R_ij = float(R[sid].get(kid, 0))
                kontribusi = W_j * R_ij
                V_i       += kontribusi

                detail.append({
                    "kode_kriteria": k["kode_kriteria"],
                    "nama_kriteria": k["nama_kriteria"],
                    "nilai_mentah":  matriks[sid].get(kid, 0),
                    "normalisasi":   round(R_ij, 4),
                    "bobot":         round(W_j, 4),
                    "bobot_asli":    k["bobot"],
                    "kontribusi":    round(kontribusi, 4),
                })

            hasil.append({
                "supplier_id":   sid,
                "nama_supplier": nama_map[sid],
                "skor_akhir":    round(V_i, 4),
                "detail":        detail,
            })

        hasil.sort(key=lambda x: x["skor_akhir"], reverse=True)
        for idx, item in enumerate(hasil, start=1):
            item["peringkat"] = idx

        return ok({
            "hasil": hasil,
            "meta": {
                "total_bobot_aktif":      round(total_bobot_aktif, 4),
                "bobot_dinormalisasi":    total_bobot_aktif != 1.0,
                "jumlah_kriteria_aktif":  len(kriteria_list),
            }
        })

    except Exception as e:
        return err(str(e))
    finally:
        cur.close(); conn.close()
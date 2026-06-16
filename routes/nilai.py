from flask import Blueprint, request
from db.connection import get_db
from db.response import ok, err

nilai_bp = Blueprint("nilai", __name__)

@nilai_bp.route("/nilai", methods=["POST"])
def upsert_nilai():
    body = request.get_json()
    if not body or not all(k in body for k in ["supplier_id", "kriteria_id", "nilai"]):
        return err("supplier_id, kriteria_id, nilai wajib diisi")
    conn = get_db()
    cur  = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO tabel_nilai (supplier_id, kriteria_id, nilai)
            VALUES (%s, %s, %s)
            ON CONFLICT (supplier_id, kriteria_id) DO UPDATE SET nilai = EXCLUDED.nilai
        """, (body["supplier_id"], body["kriteria_id"], float(body["nilai"])))
        conn.commit()
        return ok({"message": "Nilai berhasil disimpan"})
    except Exception as e:
        conn.rollback(); return err(str(e))
    finally:
        cur.close(); conn.close()
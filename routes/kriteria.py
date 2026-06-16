import psycopg2.extras
from flask import Blueprint, request
from db.connection import get_db
from db.response import ok, err

kriteria_bp = Blueprint("kriteria", __name__)

@kriteria_bp.route("/kriteria", methods=["GET"])
def get_kriteria():
    conn = get_db()
    cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        cur.execute("SELECT * FROM tabel_kriteria ORDER BY kode_kriteria")
        return ok(cur.fetchall())
    except Exception as e:
        return err(str(e))
    finally:
        cur.close(); conn.close()

@kriteria_bp.route("/kriteria", methods=["POST"])
def add_kriteria():
    body = request.get_json()
    required = ["kode_kriteria", "nama_kriteria", "bobot", "jenis"]
    if not body or not all(f in body for f in required):
        return err("kode_kriteria, nama_kriteria, bobot, jenis wajib diisi")
    if body["jenis"] not in ("benefit", "cost"):
        return err("jenis harus 'benefit' atau 'cost'")
    conn = get_db()
    cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        cur.execute("""
            INSERT INTO tabel_kriteria (kode_kriteria, nama_kriteria, bobot, jenis, is_aktif)
            VALUES (%s, %s, %s, %s, TRUE) RETURNING id
        """, (body["kode_kriteria"].upper(), body["nama_kriteria"],
              float(body["bobot"]), body["jenis"]))
        new_id = cur.fetchone()["id"]
        conn.commit()
        return ok({"id": new_id, "message": "Kriteria berhasil ditambahkan"}, 201)
    except Exception as e:
        conn.rollback(); return err(str(e))
    finally:
        cur.close(); conn.close()


@kriteria_bp.route("/kriteria/bobot", methods=["PUT"])
def update_bobot_bulk():
    """
    Simpan bobot semua kriteria aktif sekaligus.
    Validasi: total bobot kriteria aktif harus = 1.0
    Body: [ { "id": 1, "bobot": 0.30 }, ... ]
    """
    body = request.get_json()
    if not body or not isinstance(body, list):
        return err("Body harus berupa array")
    total = sum(float(k.get("bobot", 0)) for k in body)
    if abs(total - 1.0) > 0.001:
        return err(f"Total bobot kriteria aktif harus = 1.0 (sekarang: {total:.3f})")
    conn = get_db()
    cur  = conn.cursor()
    try:
        for k in body:
            cur.execute(
                "UPDATE tabel_kriteria SET bobot = %s WHERE id = %s",
                (float(k["bobot"]), int(k["id"]))
            )
        conn.commit()
        return ok({"message": "Bobot berhasil disimpan"})
    except Exception as e:
        conn.rollback(); return err(str(e))
    finally:
        cur.close(); conn.close()


@kriteria_bp.route("/kriteria/<int:kid>", methods=["PUT"])
def update_kriteria(kid):
    body = request.get_json()
    if not body:
        return err("Body kosong")
    if "jenis" in body and body["jenis"] not in ("benefit", "cost"):
        return err("jenis harus 'benefit' atau 'cost'")
    conn = get_db()
    cur  = conn.cursor()
    try:
        cur.execute("""
            UPDATE tabel_kriteria
            SET nama_kriteria = COALESCE(%s, nama_kriteria),
                bobot         = COALESCE(%s, bobot),
                jenis         = COALESCE(%s, jenis)
            WHERE id = %s RETURNING id
        """, (body.get("nama_kriteria"), body.get("bobot"), body.get("jenis"), kid))
        if not cur.fetchone():
            return err("Kriteria tidak ditemukan", 404)
        conn.commit()
        return ok({"message": "Kriteria berhasil diperbarui"})
    except Exception as e:
        conn.rollback(); return err(str(e))
    finally:
        cur.close(); conn.close()


@kriteria_bp.route("/kriteria/<int:kid>/toggle", methods=["PATCH"])
def toggle_kriteria(kid):
    body = request.get_json()
    if body is None or "is_aktif" not in body:
        return err("is_aktif wajib diisi (true/false)")
    conn = get_db()
    cur  = conn.cursor()
    try:
        cur.execute("""
            UPDATE tabel_kriteria SET is_aktif = %s
            WHERE id = %s RETURNING id
        """, (bool(body["is_aktif"]), kid))
        if not cur.fetchone():
            return err("Kriteria tidak ditemukan", 404)
        conn.commit()
        label = "diaktifkan" if body["is_aktif"] else "dinonaktifkan"
        return ok({"message": f"Kriteria berhasil {label}"})
    except Exception as e:
        conn.rollback(); return err(str(e))
    finally:
        cur.close(); conn.close()


@kriteria_bp.route("/kriteria/<int:kid>", methods=["DELETE"])
def delete_kriteria(kid):
    conn = get_db()
    cur  = conn.cursor()
    try:
        cur.execute("SELECT COUNT(*) FROM tabel_nilai WHERE kriteria_id = %s", (kid,))
        count = cur.fetchone()[0]
        if count > 0:
            return err(
                f"Kriteria tidak bisa dihapus karena sudah dipakai di {count} data nilai. "
                "Nonaktifkan saja jika tidak ingin dipakai dalam perhitungan.", 400
            )
        cur.execute("DELETE FROM tabel_kriteria WHERE id = %s RETURNING id", (kid,))
        if not cur.fetchone():
            return err("Kriteria tidak ditemukan", 404)
        conn.commit()
        return ok({"message": "Kriteria berhasil dihapus"})
    except Exception as e:
        conn.rollback(); return err(str(e))
    finally:
        cur.close(); conn.close()
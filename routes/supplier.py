import psycopg2.extras
from flask import Blueprint, request
from db.connection import get_db
from db.response import ok, err

supplier_bp = Blueprint("supplier", __name__)

@supplier_bp.route("/supplier", methods=["GET"])
def get_supplier():
    conn = get_db()
    cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        cur.execute("SELECT * FROM tabel_supplier ORDER BY id")
        suppliers = cur.fetchall()
        for s in suppliers:
            cur.execute("""
                SELECT n.kriteria_id, k.kode_kriteria, k.nama_kriteria, n.nilai
                FROM tabel_nilai n
                JOIN tabel_kriteria k ON k.id = n.kriteria_id
                WHERE n.supplier_id = %s ORDER BY k.kode_kriteria
            """, (s["id"],))
            s["nilai"] = cur.fetchall()
        return ok(list(suppliers))
    except Exception as e:
        return err(str(e))
    finally:
        cur.close(); conn.close()


@supplier_bp.route("/supplier", methods=["POST"])
def add_supplier():
    body = request.get_json()
    if not body or not body.get("nama_supplier"):
        return err("nama_supplier wajib diisi")
    conn = get_db()
    cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        cur.execute("""
            INSERT INTO tabel_supplier (nama_supplier, kontak, alamat)
            VALUES (%s, %s, %s) RETURNING id
        """, (body["nama_supplier"], body.get("kontak"), body.get("alamat")))
        supplier_id = cur.fetchone()["id"]
        for kriteria_id, nilai in body.get("nilai", {}).items():
            cur.execute("""
                INSERT INTO tabel_nilai (supplier_id, kriteria_id, nilai)
                VALUES (%s, %s, %s)
                ON CONFLICT (supplier_id, kriteria_id) DO UPDATE SET nilai = EXCLUDED.nilai
            """, (supplier_id, int(kriteria_id), float(nilai)))
        conn.commit()
        return ok({"id": supplier_id, "message": "Supplier berhasil ditambahkan"}, 201)
    except Exception as e:
        conn.rollback(); return err(str(e))
    finally:
        cur.close(); conn.close()


@supplier_bp.route("/supplier/<int:sid>", methods=["DELETE"])
def delete_supplier(sid):
    conn = get_db()
    cur  = conn.cursor()
    try:
        cur.execute("DELETE FROM tabel_supplier WHERE id = %s RETURNING id", (sid,))
        if not cur.fetchone():
            return err("Supplier tidak ditemukan", 404)
        conn.commit()
        return ok({"message": f"Supplier ID {sid} berhasil dihapus"})
    except Exception as e:
        conn.rollback(); return err(str(e))
    finally:
        cur.close(); conn.close()
"""
data.py - lapisan akses database (MySQL) untuk aplikasi Split Bill.

Tugas file ini hanya: simpan dan baca data. Perhitungan (bagi rata, pajak,
pembulatan) ada di logic.py.

Install dulu:  pip install pymysql

Pengaturan koneksi dibaca dari environment variable, supaya password
tidak pernah ditulis di kode (dan tidak ikut ke GitHub):
    DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME
Default-nya cocok untuk XAMPP di laptop (root, tanpa password).
UPDATE: ada referral code yash
"""

# ---------------------------------------------------------------
# Users (Login / Register)
# ---------------------------------------------------------------
def login_or_register_user(name, email, phone):
    """Cek email di tabel users; update jika ada, insert baru jika belum ada."""
    existing_user = _query(
        "SELECT id, name, email, phone FROM users WHERE email = %s",
        (email,),
        one=True,
    )
    if existing_user:
        _execute(
            "UPDATE users SET name = %s, phone = %s WHERE id = %s",
            (name, phone, existing_user["id"]),
        )
        existing_user["name"] = name
        existing_user["phone"] = phone
        return existing_user, "logged_in"

    new_id = _execute(
        "INSERT INTO users (name, email, phone) VALUES (%s, %s, %s)",
        (name, email, phone),
    )
    return {
        "id": new_id,
        "name": name,
        "email": email,
        "phone": phone,
    }, "registered"

import os
import secrets
import string

import pymysql
from pymysql.cursors import DictCursor

# Kalau python-dotenv terpasang (pip install python-dotenv), isi file .env
# otomatis dibaca. Kalau tidak, environment variable biasa tetap bekerja.
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


# ---------------------------------------------------------------
# Koneksi dan helper
# ---------------------------------------------------------------
def get_conn(with_db=True):
    """
    Buka koneksi ke MySQL.
    - Lokal (XAMPP): tidak perlu atur apa-apa.
    - Cloud: isi DB_HOST, DB_PORT, DB_USER, DB_PASSWORD dan set DB_SSL=1
      (database cloud biasanya mewajibkan koneksi terenkripsi).
    with_db=False dipakai import_sql.py, karena database belum ada saat import pertama.
    """
    kwargs = {}
    if os.environ.get("DB_SSL", "0") == "1":
        import certifi  # pip install certifi

        kwargs["ssl"] = {"ca": certifi.where()}

    return pymysql.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", ""),
        database=os.environ.get("DB_NAME", "splitbill") if with_db else None,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False,
        **kwargs,
    )


def _query(sql, params=(), one=False):
    """Jalankan SELECT. Kembalikan satu dict (one=True) atau list of dict."""
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone() if one else cur.fetchall()
    finally:
        conn.close()


def _execute(sql, params=()):
    """Jalankan INSERT/UPDATE/DELETE. Kembalikan id baris baru (kalau ada)."""
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            new_id = cur.lastrowid
        conn.commit()
        return new_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _generate_share_code(length=6):
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


# ---------------------------------------------------------------
# Bill, peserta, item
# ---------------------------------------------------------------
def create_bill(title, tax=0, service=0, discount=0, owner_id=None):
    """Buat bill baru. Kembalikan (bill_id, share_code)."""
    for _ in range(5):  # ulangi kalau kebetulan kode kembar
        code = _generate_share_code()
        try:
            bill_id = _execute(
                "INSERT INTO bills (owner_id, title, share_code, tax_amount, "
                "service_amount, discount_amount) VALUES (%s, %s, %s, %s, %s, %s)",
                (owner_id, title, code, tax, service, discount),
            )
            return bill_id, code
        except pymysql.err.IntegrityError:
            continue
    raise RuntimeError("Gagal membuat share_code unik")


def add_participant(bill_id, name, user_id=None):
    return _execute(
        "INSERT INTO participants (bill_id, user_id, display_name) VALUES (%s, %s, %s)",
        (bill_id, user_id, name),
    )


def add_item(bill_id, name, price, qty=1):
    return _execute(
        "INSERT INTO bill_items (bill_id, name, price, qty) VALUES (%s, %s, %s, %s)",
        (bill_id, name, price, qty),
    )


def set_item_shares(item_id, shares):
    """
    Tentukan siapa saja yang menanggung item ini.
    shares = {participant_id: units}, contoh {1: 1, 2: 1, 3: 1} = dibagi rata bertiga.
    Memanggil ulang akan menimpa pembagian sebelumnya.
    """
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM item_shares WHERE item_id = %s", (item_id,))
            cur.executemany(
                "INSERT INTO item_shares (item_id, participant_id, units) VALUES (%s, %s, %s)",
                [(item_id, pid, units) for pid, units in shares.items()],
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_bill(bill_id):
    """
    Ambil satu bill lengkap untuk dikirim ke logic.py. Bentuknya:
    {
      "id", "title", "share_code", "tax_amount", "service_amount",
      "discount_amount", "status", "created_at",
      "participants": [{"id", "display_name", ...}],
      "items": [{"id", "name", "price", "qty", "shares": {participant_id: units}}],
      "settlements": [{"id", "from_id", "to_id", "amount", "is_paid", ...}],
    }
    Kembalikan None kalau bill tidak ada.
    """
    bill = _query("SELECT * FROM bills WHERE id = %s", (bill_id,), one=True)
    if bill is None:
        return None

    bill["participants"] = _query(
        "SELECT * FROM participants WHERE bill_id = %s ORDER BY id", (bill_id,)
    )
    items = _query("SELECT * FROM bill_items WHERE bill_id = %s ORDER BY id", (bill_id,))
    share_rows = _query(
        "SELECT s.item_id, s.participant_id, s.units FROM item_shares s "
        "JOIN bill_items i ON i.id = s.item_id WHERE i.bill_id = %s",
        (bill_id,),
    )
    for item in items:
        item["shares"] = {
            r["participant_id"]: r["units"] for r in share_rows if r["item_id"] == item["id"]
        }
    bill["items"] = items
    bill["settlements"] = _query(
        "SELECT * FROM settlements WHERE bill_id = %s ORDER BY id", (bill_id,)
    )
    return bill


def get_bill_by_code(share_code):
    row = _query("SELECT id FROM bills WHERE share_code = %s", (share_code,), one=True)
    return get_bill(row["id"]) if row else None


# ---------------------------------------------------------------
# Riwayat dan status pembayaran
# ---------------------------------------------------------------
def list_history():
    """Daftar semua bill, terbaru di atas, lengkap dengan ringkasan status bayar."""
    return _query(
        "SELECT b.id, b.title, b.share_code, b.status, b.created_at, "
        "  (SELECT COALESCE(SUM(price * qty), 0) FROM bill_items WHERE bill_id = b.id) AS items_total, "
        "  (SELECT COUNT(*) FROM participants WHERE bill_id = b.id) AS num_participants, "
        "  (SELECT COUNT(*) FROM settlements WHERE bill_id = b.id AND is_paid = 0) AS unpaid_count "
        "FROM bills b ORDER BY b.created_at DESC, b.id DESC"
    )


def save_settlements(bill_id, debts):
    """
    Simpan hasil hitungan "siapa utang ke siapa" dari logic.py.
    debts = [(from_participant_id, to_participant_id, amount), ...]
    Memanggil ulang akan menimpa daftar lama untuk bill ini.
    """
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM settlements WHERE bill_id = %s", (bill_id,))
            cur.executemany(
                "INSERT INTO settlements (bill_id, from_id, to_id, amount) VALUES (%s, %s, %s, %s)",
                [(bill_id, f, t, amt) for f, t, amt in debts],
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def mark_settlement_paid(settlement_id, paid=True):
    """Tandai satu utang lunas (atau batalkan). Bill otomatis 'settled' kalau semua lunas."""
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE settlements SET is_paid = %s, paid_at = IF(%s, NOW(), NULL) WHERE id = %s",
                (1 if paid else 0, 1 if paid else 0, settlement_id),
            )
            cur.execute("SELECT bill_id FROM settlements WHERE id = %s", (settlement_id,))
            row = cur.fetchone()
            if row:
                cur.execute(
                    "SELECT COUNT(*) AS unpaid FROM settlements WHERE bill_id = %s AND is_paid = 0",
                    (row["bill_id"],),
                )
                unpaid = cur.fetchone()["unpaid"]
                cur.execute(
                    "UPDATE bills SET status = %s WHERE id = %s",
                    ("settled" if unpaid == 0 else "open", row["bill_id"]),
                )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ---------------------------------------------------------------
# Tempat makan (filter budget / jenis makanan / acak)
# ---------------------------------------------------------------
def _restaurant_filter(max_price=None, cuisine=None):
    where, params = "WHERE 1=1", []
    if max_price is not None:
        where += " AND avg_price <= %s"
        params.append(max_price)
    if cuisine:
        where += " AND cuisine = %s"
        params.append(cuisine)
    return where, params


def list_cuisines():
    """Daftar jenis makanan yang ada, untuk isi dropdown filter."""
    rows = _query("SELECT DISTINCT cuisine FROM restaurants ORDER BY cuisine")
    return [r["cuisine"] for r in rows]


def list_restaurants(max_price=None, cuisine=None):
    where, params = _restaurant_filter(max_price, cuisine)
    return _query(f"SELECT * FROM restaurants {where} ORDER BY avg_price", params)


def random_restaurant(max_price=None, cuisine=None):
    """Satu tempat makan acak yang cocok dengan filter. None kalau tidak ada yang cocok."""
    where, params = _restaurant_filter(max_price, cuisine)
    return _query(f"SELECT * FROM restaurants {where} ORDER BY RAND() LIMIT 1", params, one=True)


# ---------------------------------------------------------------
# Tes cepat:  python data.py
# ---------------------------------------------------------------
if __name__ == "__main__":
    print("Riwayat:")
    for row in list_history():
        print(" ", row)

    print("\nJenis makanan:", list_cuisines())
    print("Acak (maks 40.000):", random_restaurant(max_price=40000))

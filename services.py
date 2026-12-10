"""services.py - lapisan layanan untuk halaman web SplitBill.

Halaman di web_UI/ butuh beberapa query gabungan dan satu transaksi simpan
yang tidak disediakan data.py. Semua fungsi di sini dibangun DI ATAS
primitif data.py (get_conn, _query, _generate_share_code), jadi data.py
tidak perlu diubah.

Isi:
    hitung_total          - total tagihan dari struk (BR-3a)
    save_full_bill        - simpan bill lengkap dalam satu transaksi
    list_bills_for_owner  - daftar bill milik satu user + ringkasan
    get_bill_settlements  - utang pada satu bill + nama debitur/kreditur
    get_user_balance      - ringkasan piutang/utang user
    list_shared_bills     - bill milik user yang bisa dibagikan
    get_bill_participants - peserta satu bill
    find_bill_by_code     - cari bill dari kode yang dibagikan
    join_bill_by_code     - gabungkan user ke bill lewat kode
    list_joined_bills     - bill orang lain yang diikuti user
    list_bills_for_user   - bill milik user + yang diikuti (untuk Settlements)
"""

import data


# ---------------------------------------------------------------
# Hitungan total (BR-3a)
# ---------------------------------------------------------------
def hitung_total(items, pajak_persen=0, service_persen=0):
    """Total tagihan menurut struk: subtotal, service, pajak, grand total.

    `items` = [{"harga": <line total>, ...}, ...]. Service dihitung dari
    subtotal, lalu pajak dihitung dari (subtotal + service).
    """
    subtotal = sum(int(item["harga"]) for item in items)
    service_amount = round(subtotal * service_persen / 100)
    tax_amount = round((subtotal + service_amount) * pajak_persen / 100)
    return {
        "subtotal": subtotal,
        "service_amount": service_amount,
        "tax_amount": tax_amount,
        "grand_total": subtotal + service_amount + tax_amount,
    }


# ---------------------------------------------------------------
# Simpan bill lengkap (FR-5.1, FR-5.3, FR-5.4)
# ---------------------------------------------------------------
def save_full_bill(
    owner_id,
    title,
    participant_names,
    items,
    tax_amount,
    service_amount,
    payer_name,
    total_paid,
    hasil_split,
):
    """Simpan satu bill lengkap dalam SATU transaksi.

    `items` = [{"name", "price", "qty", "shared_by": [nama, ...]}, ...].
    `hasil_split` = {nama: jumlah} dari logic.py; baris settlement dibuat
    untuk setiap peserta selain payer dengan jumlah > 0.

    Kembalikan (share_code, None) kalau sukses, (None, pesan_error) kalau gagal.
    Semua bagian bill di-rollback bila ada langkah yang gagal.
    """
    conn = None
    try:
        conn = data.get_conn()
        cursor = conn.cursor()

        share_code = None
        for _ in range(5):  # ulangi kalau share_code kebetulan kembar
            kandidat = data._generate_share_code()
            cursor.execute("SELECT 1 FROM bills WHERE share_code = %s", (kandidat,))
            if cursor.fetchone() is None:
                share_code = kandidat
                break
        if share_code is None:
            raise RuntimeError("Gagal membuat share_code unik")

        cursor.execute(
            "INSERT INTO bills (owner_id, title, share_code, tax_amount, "
            "service_amount, discount_amount) VALUES (%s, %s, %s, %s, %s, 0)",
            (owner_id, title, share_code, tax_amount, service_amount),
        )
        bill_id = cursor.lastrowid

        # Peserta pertama adalah pemilik akun (UI menaruh user login di depan).
        participant_ids = {}
        for index, name in enumerate(participant_names):
            cursor.execute(
                "INSERT INTO participants (bill_id, user_id, display_name) "
                "VALUES (%s, %s, %s)",
                (bill_id, owner_id if index == 0 else None, name),
            )
            participant_ids[name] = cursor.lastrowid

        for item in items:
            cursor.execute(
                "INSERT INTO bill_items (bill_id, name, price, qty) "
                "VALUES (%s, %s, %s, %s)",
                (bill_id, item["name"], item["price"], item["qty"]),
            )
            item_id = cursor.lastrowid
            for name in item["shared_by"]:
                cursor.execute(
                    "INSERT INTO item_shares (item_id, participant_id, units) "
                    "VALUES (%s, %s, 1)",
                    (item_id, participant_ids[name]),
                )

        payer_id = participant_ids[payer_name]
        cursor.execute(
            "INSERT INTO payments (bill_id, paid_by, amount) VALUES (%s, %s, %s)",
            (bill_id, payer_id, total_paid),
        )

        for name, owed in hasil_split.items():
            if name == payer_name or owed <= 0:
                continue  # FR-6.2: payer tidak punya utang ke dirinya sendiri
            cursor.execute(
                "INSERT INTO settlements (bill_id, from_id, to_id, amount, is_paid) "
                "VALUES (%s, %s, %s, %s, FALSE)",
                (bill_id, participant_ids[name], payer_id, int(owed)),
            )

        conn.commit()
        return share_code, None

    except Exception as err:  # UI menampilkan pesan, bukan traceback (NFR-6)
        if conn:
            conn.rollback()
        return None, f"Database error: {err}"
    finally:
        if conn:
            conn.close()


# ---------------------------------------------------------------
# Riwayat bill (FR-7.1, FR-7.2)
# ---------------------------------------------------------------
def list_bills_for_owner(owner_id):
    """Bill milik satu user, terbaru di atas, lengkap dengan ringkasan.

    Tiap baris membawa payer, jumlah peserta, grand total, dan jumlah utang
    yang belum lunas â€” semua yang dibutuhkan satu baris ledger.
    """
    bills = data._query(
        "SELECT b.id, b.title, b.share_code, b.status, b.created_at, "
        "       b.tax_amount, b.service_amount, "
        "  (SELECT COALESCE(SUM(price * qty), 0) FROM bill_items "
        "     WHERE bill_id = b.id) AS subtotal, "
        "  (SELECT COUNT(*) FROM participants WHERE bill_id = b.id) AS num_participants, "
        "  (SELECT COUNT(*) FROM settlements WHERE bill_id = b.id AND is_paid = 0) "
        "     AS unpaid_count, "
        "  (SELECT COUNT(*) FROM settlements WHERE bill_id = b.id) AS settlement_count, "
        "  (SELECT p.display_name FROM payments pay "
        "     JOIN participants p ON p.id = pay.paid_by WHERE pay.bill_id = b.id "
        "     ORDER BY pay.id LIMIT 1) AS payer_name "
        "FROM bills b WHERE b.owner_id = %s ORDER BY b.created_at DESC, b.id DESC",
        (owner_id,),
    )
    for bill in bills:
        bill["grand_total"] = (
            int(bill.get("subtotal") or 0)
            + int(bill.get("service_amount") or 0)
            + int(bill.get("tax_amount") or 0)
        )
        bill["payer_name"] = bill.get("payer_name") or "-"
    return bills


def get_bill_settlements(bill_id):
    """Utang pada satu bill beserta nama debitur/kreditur."""
    return data._query(
        "SELECT s.id, s.amount, s.is_paid, s.paid_at, "
        "       p_from.display_name AS debtor, p_to.display_name AS creditor, "
        "       s.from_id, s.to_id "
        "FROM settlements s "
        "JOIN participants p_from ON s.from_id = p_from.id "
        "JOIN participants p_to ON s.to_id = p_to.id "
        "WHERE s.bill_id = %s ORDER BY s.is_paid, s.id",
        (bill_id,),
    )


# ---------------------------------------------------------------
# Ringkasan saldo user
# ---------------------------------------------------------------
def get_user_balance(owner_id):
    """Ringkasan uang untuk halaman Bills.

    Piutang = settlement belum lunas yang krediturnya user ini.
    Utang   = settlement belum lunas yang debiturnya user ini.
    """
    piutang = data._query(
        "SELECT COALESCE(SUM(s.amount), 0) AS total, COUNT(*) AS jumlah "
        "FROM settlements s JOIN participants p ON p.id = s.to_id "
        "WHERE p.user_id = %s AND s.is_paid = 0",
        (owner_id,),
        one=True,
    ) or {"total": 0, "jumlah": 0}

    utang = data._query(
        "SELECT COALESCE(SUM(s.amount), 0) AS total, COUNT(*) AS jumlah "
        "FROM settlements s JOIN participants p ON p.id = s.from_id "
        "WHERE p.user_id = %s AND s.is_paid = 0",
        (owner_id,),
        one=True,
    ) or {"total": 0, "jumlah": 0}

    jumlah_bill = data._query(
        "SELECT COUNT(*) AS total, "
        "  COALESCE(SUM(CASE WHEN status = 'open' THEN 1 ELSE 0 END), 0) AS open, "
        "  COALESCE(SUM(CASE WHEN status = 'settled' THEN 1 ELSE 0 END), 0) AS settled "
        "FROM bills WHERE owner_id = %s",
        (owner_id,),
        one=True,
    ) or {"total": 0, "open": 0, "settled": 0}

    return {
        "owed_to_you": int(piutang["total"] or 0),
        "owed_to_you_count": int(piutang["jumlah"] or 0),
        "you_owe": int(utang["total"] or 0),
        "you_owe_count": int(utang["jumlah"] or 0),
        "net": int(piutang["total"] or 0) - int(utang["total"] or 0),
        "bill_count": int(jumlah_bill["total"] or 0),
        "open_count": int(jumlah_bill["open"] or 0),
        "settled_count": int(jumlah_bill["settled"] or 0),
    }




# ---------------------------------------------------------------
# Berbagi bill lewat kode (share_code)
# ---------------------------------------------------------------
# Bill yang di-share memakai share_code yang sudah ada di tabel bills
# (lihat schema: "untuk link yang dibagikan ke teman"). Tidak ada tabel
# baru: teman yang bergabung cukup menjadi baris di tabel participants,
# jadi data.py tetap tidak perlu diubah.

def list_shared_bills(owner_id):
    """Bill milik user yang bisa dibagikan, plus jumlah peserta dan kode."""
    bills = data._query(
        "SELECT b.id, b.title, b.share_code, b.status, b.created_at, "
        "  (SELECT COUNT(*) FROM participants WHERE bill_id = b.id) AS num_participants, "
        "  (SELECT COALESCE(SUM(price * qty), 0) FROM bill_items "
        "     WHERE bill_id = b.id) AS subtotal, "
        "       b.tax_amount, b.service_amount "
        "FROM bills b WHERE b.owner_id = %s ORDER BY b.created_at DESC, b.id DESC",
        (owner_id,),
    )
    for bill in bills:
        bill["grand_total"] = (
            int(bill.get("subtotal") or 0)
            + int(bill.get("service_amount") or 0)
            + int(bill.get("tax_amount") or 0)
        )
    return bills


def get_bill_participants(bill_id):
    """Peserta satu bill, urut sesuai urutan bergabung."""
    return data._query(
        "SELECT p.id, p.user_id, p.display_name, u.email "
        "FROM participants p LEFT JOIN users u ON u.id = p.user_id "
        "WHERE p.bill_id = %s ORDER BY p.id",
        (bill_id,),
    )


def find_bill_by_code(share_code):
    """Cari bill dari kode yang dibagikan. Kembalikan None kalau tidak ada.

    Kode dinormalkan (huruf besar, tanpa spasi) supaya teman boleh mengetik
    dengan huruf kecil atau menyertakan spasi.
    """
    code = (share_code or "").strip().upper().replace(" ", "")
    if not code:
        return None
    row = data._query(
        "SELECT b.id, b.title, b.share_code, b.status, b.created_at, "
        "  (SELECT COUNT(*) FROM participants WHERE bill_id = b.id) AS num_participants, "
        "  (SELECT COALESCE(SUM(price * qty), 0) FROM bill_items "
        "     WHERE bill_id = b.id) AS subtotal, "
        "       b.tax_amount, b.service_amount "
        "FROM bills b WHERE b.share_code = %s",
        (code,),
        one=True,
    )
    if row is None:
        return None
    row["grand_total"] = (
        int(row.get("subtotal") or 0)
        + int(row.get("service_amount") or 0)
        + int(row.get("tax_amount") or 0)
    )
    return row


def join_bill_by_code(share_code, user_id, display_name=None):
    """Gabungkan user ke bill lewat kode. Kembalikan (bill, None) atau (None, error).

    Memakai primitif data.py: get_bill_by_code() untuk mencari bill dan
    add_participant() untuk mendaftarkan peserta. Kalau user sudah menjadi
    peserta, tidak ada baris ganda yang dibuat.
    """
    bill = data.get_bill_by_code((share_code or "").strip().upper().replace(" ", ""))
    if bill is None:
        return None, "That code doesn't match any bill. Check it and try again."

    for peserta in bill["participants"]:
        if peserta.get("user_id") == user_id:
            return bill, None  # sudah bergabung, tidak perlu baris baru

    nama = (display_name or "").strip() or "Guest"
    data.add_participant(bill["id"], nama, user_id)
    return data.get_bill(bill["id"]), None


def list_joined_bills(user_id):
    """Bill milik orang lain yang diikuti user ini lewat kode share."""
    bills = data._query(
        "SELECT b.id, b.title, b.share_code, b.status, b.created_at, "
        "       p.display_name AS my_name, "
        "  (SELECT COUNT(*) FROM participants WHERE bill_id = b.id) AS num_participants, "
        "  (SELECT COALESCE(SUM(price * qty), 0) FROM bill_items "
        "     WHERE bill_id = b.id) AS subtotal, "
        "       b.tax_amount, b.service_amount, "
        "  (SELECT u.name FROM users u WHERE u.id = b.owner_id) AS owner_name "
        "FROM bills b JOIN participants p ON p.bill_id = b.id "
        "WHERE p.user_id = %s AND (b.owner_id IS NULL OR b.owner_id <> %s) "
        "ORDER BY b.created_at DESC, b.id DESC",
        (user_id, user_id),
    )
    for bill in bills:
        bill["grand_total"] = (
            int(bill.get("subtotal") or 0)
            + int(bill.get("service_amount") or 0)
            + int(bill.get("tax_amount") or 0)
        )
    return bills


def list_bills_for_user(user_id):
    """Semua bill yang relevan untuk user: miliknya sendiri + yang diikuti.

    Dipakai halaman Settlements supaya teman yang bergabung lewat kode bisa
    membuka tracker bill tersebut, bukan hanya pemilik bill.
    """
    bills = data._query(
        "SELECT b.id, b.title, b.share_code, b.status, b.created_at, "
        "       b.tax_amount, b.service_amount, "
        "  (SELECT COALESCE(SUM(price * qty), 0) FROM bill_items "
        "     WHERE bill_id = b.id) AS subtotal, "
        "  (SELECT COUNT(*) FROM participants WHERE bill_id = b.id) AS num_participants, "
        "  (SELECT COUNT(*) FROM settlements WHERE bill_id = b.id AND is_paid = 0) "
        "     AS unpaid_count, "
        "  (SELECT COUNT(*) FROM settlements WHERE bill_id = b.id) AS settlement_count, "
        "  (SELECT p.display_name FROM payments pay "
        "     JOIN participants p ON p.id = pay.paid_by WHERE pay.bill_id = b.id "
        "     ORDER BY pay.id LIMIT 1) AS payer_name, "
        "  (SELECT u.name FROM users u WHERE u.id = b.owner_id) AS owner_name, "
        "  (b.owner_id = %s) AS is_owner "
        "FROM bills b "
        "WHERE b.owner_id = %s "
        "   OR EXISTS (SELECT 1 FROM participants p2 "
        "                WHERE p2.bill_id = b.id AND p2.user_id = %s) "
        "ORDER BY b.created_at DESC, b.id DESC",
        (user_id, user_id, user_id),
    )
    for bill in bills:
        bill["grand_total"] = (
            int(bill.get("subtotal") or 0)
            + int(bill.get("service_amount") or 0)
            + int(bill.get("tax_amount") or 0)
        )
        bill["payer_name"] = bill.get("payer_name") or "-"
        bill["is_owner"] = bool(bill.get("is_owner"))
    return bills

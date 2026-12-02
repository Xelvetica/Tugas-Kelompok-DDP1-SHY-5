"""
import_sql.py - jalankan file .sql ke database lewat Python.

Dipakai untuk mengisi database cloud, karena phpMyAdmin XAMPP hanya
terhubung ke database di laptopmu.

Cara pakai (koneksi dibaca dari .env / environment variable, sama seperti data.py):
    python import_sql.py database

"database" adalah nama folder tempat schema_mysql.sql, seed.sql, dan
restaurants.sql berada.

Kalau database splitbill sudah ada (misalnya import sebelumnya gagal di
tengah jalan atau sudah pernah dijalankan), ulangi dari nol dengan:
    python import_sql.py database --reset

PERINGATAN: --reset MENGHAPUS database splitbill beserta seluruh isinya.
"""

import pathlib
import re
import sys

import data

# Urutan penting: skema dulu, baru data
FILES = ["schema_mysql.sql", "seed.sql", "restaurants.sql"]


def split_statements(text):
    """Pecah isi file SQL jadi perintah-perintah terpisah (buang komentar)."""
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        line = re.split(r"\s--\s", line)[0]  # buang komentar di ujung baris
        lines.append(line)
    cleaned = "\n".join(lines)
    return [s.strip() for s in cleaned.split(";") if s.strip()]


def main(folder, reset=False):
    conn = data.get_conn(with_db=False)
    try:
        with conn.cursor() as cur:
            if reset:
                # Hapus database lama (beserta isinya) supaya import mulai dari nol
                cur.execute("DROP DATABASE IF EXISTS splitbill")
                conn.commit()
                print("Database splitbill lama dihapus")
            for name in FILES:
                path = pathlib.Path(folder) / name
                statements = split_statements(path.read_text(encoding="utf-8"))
                for stmt in statements:
                    cur.execute(stmt)
                conn.commit()
                print(f"OK: {name} ({len(statements)} perintah)")
    finally:
        conn.close()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0] if args else "database", reset="--reset" in sys.argv)

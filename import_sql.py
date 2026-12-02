"""
import_sql.py - jalankan file .sql ke database lewat Python.

Dipakai untuk mengisi database cloud, karena phpMyAdmin XAMPP hanya
terhubung ke database di laptopmu.

Cara pakai (koneksi dibaca dari .env / environment variable, sama seperti data.py):
    python import_sql.py database

"database" adalah nama folder tempat schema_mysql.sql, seed.sql, dan
restaurants.sql berada. Jalankan SEKALI pada database yang masih kosong.
Kalau gagal di tengah jalan, hapus database splitbill di cloud lalu ulangi.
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


def main(folder):
    conn = data.get_conn(with_db=False)
    try:
        with conn.cursor() as cur:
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
    main(sys.argv[1] if len(sys.argv) > 1 else "database")

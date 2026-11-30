"""Tes untuk logic.py. Jalankan dengan:  python test_logic.py"""
from logic import bagi_rata, bagi_per_item


def tes_bagi_rata_pas():
    hasil = bagi_rata(400000, ["Ani", "Budi", "Cici", "Dedi"])
    assert hasil == {"Ani": 100000, "Budi": 100000, "Cici": 100000, "Dedi": 100000}


def tes_bagi_rata_ada_sisa():
    hasil = bagi_rata(100000, ["Ani", "Budi", "Cici"])
    assert hasil == {"Ani": 33334, "Budi": 33333, "Cici": 33333}
    assert sum(hasil.values()) == 100000


def tes_per_item_tanpa_pajak():
    items = [
        {"nama": "Nasi goreng", "harga": 25000, "pemakan": ["Ani"]},
        {"nama": "Es teh", "harga": 5000, "pemakan": ["Ani"]},
        {"nama": "Mie ayam", "harga": 20000, "pemakan": ["Budi"]},
    ]
    hasil = bagi_per_item(items, ["Ani", "Budi"])
    assert hasil == {"Ani": 30000, "Budi": 20000}


def tes_item_patungan_plus_pajak():
    items = [
        {"nama": "Pizza", "harga": 60000, "pemakan": ["Ani", "Budi", "Cici"]},
        {"nama": "Es teh", "harga": 5000, "pemakan": ["Ani"]},
    ]
    hasil = bagi_per_item(items, ["Ani", "Budi", "Cici"], pajak_persen=10)
    assert hasil == {"Ani": 27500, "Budi": 22000, "Cici": 22000}


def tes_service_dan_pajak():
    items = [{"nama": "Steak", "harga": 100000, "pemakan": ["Ani"]}]
    hasil = bagi_per_item(items, ["Ani"], pajak_persen=10, service_persen=5)
    assert hasil == {"Ani": 115500}   # 100000 + 5000 service + 10500 pajak


def tes_pembulatan_total_tetap():
    # 10000 dibagi 3 orang tidak habis; total harus tetap 10000
    items = [{"nama": "Snack", "harga": 10000, "pemakan": ["Ani", "Budi", "Cici"]}]
    hasil = bagi_per_item(items, ["Ani", "Budi", "Cici"])
    assert sum(hasil.values()) == 10000


if __name__ == "__main__":
    semua_tes = [
        tes_bagi_rata_pas,
        tes_bagi_rata_ada_sisa,
        tes_per_item_tanpa_pajak,
        tes_item_patungan_plus_pajak,
        tes_service_dan_pajak,
        tes_pembulatan_total_tetap,
    ]
    for tes in semua_tes:
        tes()
        print("LULUS:", tes.__name__)
    print("Semua tes lulus!")
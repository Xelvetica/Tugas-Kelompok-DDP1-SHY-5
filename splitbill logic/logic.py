"""logic.py - otak hitungan aplikasi bagi tagihan (bagian B).

Semua uang dalam rupiah (bilangan bulat). File ini TIDAK tahu apa-apa soal
tampilan web atau penyimpanan data, cuma menghitung.

Format data yang dipakai:
    peserta = ["Ani", "Budi", "Cici"]
    items = [
        {"nama": "Nasi goreng", "harga": 25000, "pemakan": ["Ani"]},
        {"nama": "Pizza",       "harga": 60000, "pemakan": ["Ani", "Budi", "Cici"]},
    ]
"""


def bagi_rata(total, peserta):
    """Bagi total sama rata. Sisa rupiah dibagi 1-1 ke orang-orang pertama.

    Contoh: 100000 dibagi 3 orang -> 33334, 33333, 33333 (total tetap 100000).
    """
    if len(peserta) == 0:
        raise ValueError("Peserta tidak boleh kosong")

    dasar = total // len(peserta)          # bagian dasar tiap orang
    sisa = total - dasar * len(peserta)    # sisa rupiah yang belum terbagi

    hasil = {nama: dasar for nama in peserta}
    for nama in peserta[:sisa]:            # sisa selalu lebih kecil dari jumlah orang
        hasil[nama] += 1
    return hasil


def hitung_subtotal(items, peserta):
    """Hitung subtotal tiap orang dari item yang dia makan (belum pajak).

    Kalau satu item dimakan beberapa orang, harganya dibagi rata ke mereka.
    """
    subtotal = {nama: 0 for nama in peserta}
    for item in items:
        if len(item["pemakan"]) == 0:
            raise ValueError(f"Item '{item['nama']}' belum ada yang makan")
        bagian = item["harga"] / len(item["pemakan"])
        for nama in item["pemakan"]:
            subtotal[nama] += bagian
    return subtotal


def tambah_pajak_service(subtotal, pajak_persen=0, service_persen=0):
    """Tambahkan service dan pajak secara proporsional ke subtotal tiap orang.

    Asumsi: service dihitung dari subtotal, lalu pajak dihitung dari
    (subtotal + service). Ini umum di restoran Indonesia, tapi cek struk kalian.
    """
    hasil = {}
    for nama, sub in subtotal.items():
        service = sub * service_persen / 100
        pajak = (sub + service) * pajak_persen / 100
        hasil[nama] = sub + service + pajak
    return hasil


def bulatkan(hasil_float):
    """Bulatkan ke rupiah utuh TANPA mengubah total keseluruhan.

    Tiap orang dibulatkan ke bawah dulu, lalu sisa rupiahnya diberikan
    ke orang yang pecahannya paling besar.
    """
    total = round(sum(hasil_float.values()))
    hasil = {nama: int(nilai) for nama, nilai in hasil_float.items()}
    sisa = total - sum(hasil.values())

    # urutkan nama dari pecahan terbesar ke terkecil
    urutan = sorted(hasil_float, key=lambda n: hasil_float[n] - hasil[n], reverse=True)
    for nama in urutan[:sisa]:
        hasil[nama] += 1
    return hasil


def bagi_per_item(items, peserta, pajak_persen=0, service_persen=0):
    """Fungsi utama untuk mode "bagi per item". Return {nama: jumlah bayar}."""
    subtotal = hitung_subtotal(items, peserta)
    dengan_pajak = tambah_pajak_service(subtotal, pajak_persen, service_persen)
    return bulatkan(dengan_pajak)
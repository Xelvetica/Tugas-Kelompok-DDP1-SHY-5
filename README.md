# Tugas Kelompok DDP-1 SHY 5
# Split Bill

Aplikasi web untuk membagi tagihan bersama secara adil dan mencatat siapa yang sudah membayar serta siapa yang masih berutang. Dibuat dengan Python, Streamlit, dan MySQL.

**Demo:** https://splitbill-shy5.streamlit.app

## Latar Belakang Masalah
Makan bersama, bepergian, atau patungan sering dilakukan berkelompok, terutama oleh mahasiswa. Setelah itu muncul satu tagihan yang harus dibagi, padahal tiap orang memesan menu berbeda, dan biaya tambahan seperti pajak dan biaya layanan juga harus dibagi adil.

Jika dihitung manual, pembagian rentan salah, memakan waktu, dan bisa memicu perselisihan. Perhitungan manual juga tidak terdokumentasi, sehingga sulit menelusuri siapa yang sudah membayar dan siapa yang masih berutang.

## Fitur
- **Sign In / Login** untuk masuk ke aplikasi.
- **Bills**: dashboard berisi daftar dan total tagihan.
- **Record Bill**: mencatat tagihan beserta peserta dan item.
- **Bagi rata atau per item**: satu item bisa ditanggung beberapa orang dengan porsi masing-masing.
- **Pajak dan service charge** dihitung dalam bagian tiap orang.
- **Pembulatan adil** (*Largest Remainder Method*): total semua bagian selalu sama dengan total tagihan.
- **Settlements**: melacak utang dan status pembayaran.
- **Referral**: halaman sistem referral.

## Tech Stack
| Komponen | Teknologi |
|---|---|
| Bahasa | Python |
| Tampilan | Streamlit, CSS custom |
| Koneksi database | PyMySQL |
| Database | MySQL (XAMPP lokal) / TiDB Cloud |
| Deploy | Streamlit Community Cloud |

## Struktur Proyek
```
├── .vscode/
|   └── settings.json                             # pengaturan editor VS Code
├── database/
│   ├── schema_mysql.sql                          # struktur tabel
│   ├── seed.sql                                  # data awal
│   └── restaurants.sql                           # data restoran
├── splitbill logic/
│   ├── logic.py                                  # perhitungan pembagian
│   └── test_logic.py                             # unit test
├── web_UI/
│   ├── .streamlit/
|   |   └── config.toml                           # token tema (warna, font)
│   ├── Design/                                   # rancangan tampilan
|   |   ├── splitbill_bills_home/
|   |   |   └── code.html                         # mockup halaman Bills
|   |   ├── splitbill_bills_home_refined/
|   |   |   └── code.html                         # revisi mockup halaman Bills
|   |   ├── splitbill_record_split_bill/
|   |   |   └── code.html                         # mockup halaman Record Bill
|   |   └── splitbill_settlement_tracker/
|   |       └── splitbill_design_system (1).md    # panduan desain
│   ├── static/                                   # file font Circular Std
|   |   ├── CircularStd-Bold.otf
|   |   ├── CiruclarStd-Book.otf
|   |   └── CircularStd-Medium.otf
│   └── views/                                    # halaman aplikasi
│   │   ├── homePage.py                           # Bills (dashboard)
│   │   ├── loginPage.py                          # Sign In / Login
│   │   ├── referralPage.py                       # Referral
│   │   └── settlementsPage.py                    # Settlements
│   ├── DESIGN_PLAN.md                            # rencana desain
│   ├── requirements.txt                          # daftar dependensi
│   ├── splitbill_app.py                          # titik masuk aplikasi
│   ├── style.css                                 # gaya tampilan
│   └── ui.py                                     # komponen visual
├── .gitignore 
├── PRD.md
├── README.md
├── data.py                                       # akses database
├── import_sql.py                                 # import SQL ke database
└── services.py                                   # penghubung UI, logic, dan data

```

## Alur Data
Form Streamlit → `session_state` → `services.py` → `logic.py` (perhitungan) dan `data.py` (penyimpanan) → MySQL / TiDB → ditampilkan kembali di dashboard dan settlements.

## Dependensi
- Python 3
- `streamlit`
- `pymysql`
- `certifi` (untuk koneksi SSL ke database cloud)
- XAMPP (jika memakai database lokal)

## Instalasi
1. Clone repositori, lalu masuk ke folder proyek.

   ```bash
   git clone https://github.com/Xelvetica/Tugas-Kelompok-DDP1-SHY-5.git
   cd Tugas-Kelompok-DDP1-SHY-5
   ```

2. (Opsional) Buat virtual environment.

   ```bash
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   source .venv/bin/activate     # macOS / Linux
   ```

3. Pasang dependensi dari folder web_UI.

   ```bash
   cd Tugas-Kelompok-DDP1-SHY-5\web_UI
   pip install -r requirements.txt
   ```

## Konfigurasi Database

### Lokal (XAMPP)
Jalankan MySQL dari XAMPP Control Panel. Pengaturan bawaan aplikasi sudah sesuai (`localhost:3306`, user `root`, tanpa password, database `splitbill`).

### Cloud (TiDB)
Isi file `.env` dengan data koneksi dari TiDB Cloud. Jangan commit file ini ke GitHub.

```env
DB_HOST=<host>
DB_PORT=<port>
DB_USER=<user>
DB_PASSWORD=<password>
DB_NAME=splitbill
DB_SSL=1
```

### Import database

```bash
python import_sql.py
```

Opsi `--reset` tersedia untuk mengulang import dari awal. Hati-hati, data yang sudah ada dapat hilang.

## Cara Menjalankan

```bash
cd web_UI
streamlit run splitbill_app.py
```

Aplikasi terbuka di http://localhost:8501.

## Menjalankan Tes

```bash
python "splitbill logic/test_logic.py"
```

Tes mencakup 6 skenario, di antaranya bagi rata, per item, patungan, pajak + service, dan pembulatan.

## Deploy

1. Hubungkan repositori GitHub ke Streamlit Community Cloud.
2. Pilih `web_UI/splitbill_app.py` sebagai file utama.
3. Pastikan `requirements.txt` berisi dependensi di atas.
4. Masukkan variabel database TiDB di menu **Secrets**.

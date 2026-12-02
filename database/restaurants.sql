-- =====================================================
-- Tabel tempat makan (untuk fitur Pemilih Tempat Makan)
-- Jalankan SETELAH schema_mysql.sql
-- Aman dijalankan berulang kali.
--
-- PENTING: data di bawah hanya CONTOH. Ganti dengan tempat makan
-- sungguhan (nama, jenis, harga rata-rata per orang, alamat)
-- sebelum demo.
-- =====================================================

USE splitbill;

CREATE TABLE IF NOT EXISTS restaurants (
  id         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  name       VARCHAR(150) NOT NULL,
  cuisine    VARCHAR(50)  NOT NULL,       -- jenis makanan, dipakai untuk filter
  avg_price  BIGINT NOT NULL,             -- perkiraan harga rata-rata per orang (rupiah)
  address    VARCHAR(255) NULL,
  PRIMARY KEY (id),
  INDEX idx_restaurants_cuisine (cuisine),
  INDEX idx_restaurants_price (avg_price)
) ENGINE=InnoDB;

-- Kosongkan dulu supaya import ulang tidak menggandakan data
DELETE FROM restaurants;
ALTER TABLE restaurants AUTO_INCREMENT = 1;

INSERT INTO restaurants (name, cuisine, avg_price, address) VALUES
  ('[CONTOH] Rumah Makan Padang A',   'Nasi Padang',    30000,  NULL),
  ('[CONTOH] Warung Ayam Penyet B',   'Ayam & Bebek',   25000,  NULL),
  ('[CONTOH] Bebek Goreng C',         'Ayam & Bebek',   35000,  NULL),
  ('[CONTOH] Bakso Pak D',            'Mie & Bakso',    20000,  NULL),
  ('[CONTOH] Mie Ayam E',             'Mie & Bakso',    18000,  NULL),
  ('[CONTOH] Seafood Kaki Lima F',    'Seafood',        60000,  NULL),
  ('[CONTOH] Resto Seafood G',        'Seafood',       100000,  NULL),
  ('[CONTOH] Ramen H',                'Jepang',         55000,  NULL),
  ('[CONTOH] Sushi I',                'Jepang',         90000,  NULL),
  ('[CONTOH] Kafe J',                 'Kafe & Dessert', 45000,  NULL),
  ('[CONTOH] Kopi dan Roti K',        'Kafe & Dessert', 35000,  NULL),
  ('[CONTOH] Fast Food L',            'Fast Food',      40000,  NULL),
  ('[CONTOH] Sate dan Soto M',        'Sate & Soto',    28000,  NULL),
  ('[CONTOH] Steak N',                'Western',       120000,  NULL);

-- Cek hasilnya:
-- SELECT cuisine, COUNT(*) AS jumlah, MIN(avg_price) AS termurah, MAX(avg_price) AS termahal
-- FROM restaurants GROUP BY cuisine;

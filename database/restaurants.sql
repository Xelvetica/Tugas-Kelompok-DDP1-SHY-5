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
  ('Sicile',          'Western',      250000, NULL),
  ('Seba Izakaya',    'Jepang',       175000, NULL),
  ('Pancious',        'Western',      125000, NULL),
  ('Zenbu',           'Jepang',        87500, NULL),
  ('Kimukatsu',       'Jepang',        75000, NULL),
  ('Din Tai Fung',    'Chinese',      137500, NULL),
  ('Bakmi GM',        'Mie & Bakso',   62500, NULL),
  ('Pho Ba Ba',       'Vietnam',      137500, NULL),
  ('Karubi Maru',     'Jepang',        87500, NULL),
  ('Sushi Hiro',      'Jepang',       175000, NULL),
  ('Ayam Geprek & Susu (Preksu)', 'Ayam & Bebek',      25000, NULL),
  ('Little Olie',                 'Fast Food',         37500, NULL),
  ('Sei Indonesia',               'Masakan Indonesia', 37500, NULL),
  ('Ayam Geybok Bang Jarwo',      'Ayam & Bebek',      40000, NULL);

-- Cek hasilnya:
-- SELECT cuisine, COUNT(*) AS jumlah, MIN(avg_price) AS termurah, MAX(avg_price) AS termahal
-- FROM restaurants GROUP BY cuisine;

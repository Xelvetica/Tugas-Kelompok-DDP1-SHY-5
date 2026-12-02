-- =====================================================
-- Skema database: Aplikasi Split Bill (MySQL / MariaDB - XAMPP)
-- Semua nominal uang disimpan sebagai BIGINT (rupiah utuh)
-- =====================================================

CREATE DATABASE IF NOT EXISTS splitbill
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE splitbill;

-- Akun (opsional, tamu tetap bisa ikut lewat tabel participants)
CREATE TABLE users (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  name        VARCHAR(100) NOT NULL,
  email       VARCHAR(255) UNIQUE,
  phone       VARCHAR(30),
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id)
) ENGINE=InnoDB;

-- Satu kali acara makan / patungan
CREATE TABLE bills (
  id               BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  owner_id         BIGINT UNSIGNED NULL,
  title            VARCHAR(150) NOT NULL,
  share_code       VARCHAR(20) NOT NULL UNIQUE,      -- untuk link yang dibagikan ke teman
  tax_amount       BIGINT NOT NULL DEFAULT 0,
  service_amount   BIGINT NOT NULL DEFAULT 0,
  discount_amount  BIGINT NOT NULL DEFAULT 0,
  status           VARCHAR(20) NOT NULL DEFAULT 'open',  -- open | settled
  created_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  FOREIGN KEY (owner_id) REFERENCES users(id)
) ENGINE=InnoDB;

-- Peserta di tiap bill (user terdaftar atau cuma nama)
CREATE TABLE participants (
  id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  bill_id       BIGINT UNSIGNED NOT NULL,
  user_id       BIGINT UNSIGNED NULL,
  display_name  VARCHAR(100) NOT NULL,
  PRIMARY KEY (id),
  FOREIGN KEY (bill_id) REFERENCES bills(id) ON DELETE CASCADE,
  FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB;

-- Item pesanan
CREATE TABLE bill_items (
  id       BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  bill_id  BIGINT UNSIGNED NOT NULL,
  name     VARCHAR(150) NOT NULL,
  price    BIGINT NOT NULL,            -- harga satuan
  qty      INT NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  FOREIGN KEY (bill_id) REFERENCES bills(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Siapa ikut menanggung item apa (many-to-many)
CREATE TABLE item_shares (
  item_id         BIGINT UNSIGNED NOT NULL,
  participant_id  BIGINT UNSIGNED NOT NULL,
  units           INT NOT NULL DEFAULT 1,   -- porsi; default dibagi rata
  PRIMARY KEY (item_id, participant_id),
  FOREIGN KEY (item_id) REFERENCES bill_items(id) ON DELETE CASCADE,
  FOREIGN KEY (participant_id) REFERENCES participants(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Siapa yang nalangin bayar duluan
CREATE TABLE payments (
  id        BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  bill_id   BIGINT UNSIGNED NOT NULL,
  paid_by   BIGINT UNSIGNED NOT NULL,
  amount    BIGINT NOT NULL,
  PRIMARY KEY (id),
  FOREIGN KEY (bill_id) REFERENCES bills(id) ON DELETE CASCADE,
  FOREIGN KEY (paid_by) REFERENCES participants(id)
) ENGINE=InnoDB;

-- Utang antar peserta + status lunas
CREATE TABLE settlements (
  id        BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  bill_id   BIGINT UNSIGNED NOT NULL,
  from_id   BIGINT UNSIGNED NOT NULL,
  to_id     BIGINT UNSIGNED NOT NULL,
  amount    BIGINT NOT NULL,
  is_paid   BOOLEAN NOT NULL DEFAULT FALSE,
  paid_at   DATETIME NULL,
  PRIMARY KEY (id),
  FOREIGN KEY (bill_id) REFERENCES bills(id) ON DELETE CASCADE,
  FOREIGN KEY (from_id) REFERENCES participants(id),
  FOREIGN KEY (to_id)   REFERENCES participants(id)
) ENGINE=InnoDB;

-- Catatan: MySQL otomatis membuat index untuk kolom foreign key,
-- jadi tidak perlu CREATE INDEX tambahan.

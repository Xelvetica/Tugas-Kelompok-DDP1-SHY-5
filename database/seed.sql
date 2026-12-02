-- =====================================================
-- Data contoh (seed) untuk database splitbill
-- Jalankan SETELAH schema_mysql.sql
--
-- PERHATIAN: file ini mengosongkan semua tabel lebih dulu,
-- jadi data yang sudah ada di database splitbill akan terhapus.
-- =====================================================

USE splitbill;

-- Reset semua tabel: hapus dari tabel "anak" ke tabel "induk"
-- (urutan ini yang membuat foreign key tidak protes)
DELETE FROM settlements;
DELETE FROM payments;
DELETE FROM item_shares;
DELETE FROM bill_items;
DELETE FROM participants;
DELETE FROM bills;
DELETE FROM users;

-- Ulangi penomoran AUTO_INCREMENT dari 1
ALTER TABLE settlements  AUTO_INCREMENT = 1;
ALTER TABLE payments     AUTO_INCREMENT = 1;
ALTER TABLE bill_items   AUTO_INCREMENT = 1;
ALTER TABLE participants AUTO_INCREMENT = 1;
ALTER TABLE bills        AUTO_INCREMENT = 1;
ALTER TABLE users        AUTO_INCREMENT = 1;

-- -----------------------------------------------------
-- Users (akun terdaftar)
-- -----------------------------------------------------
INSERT INTO users (id, name, email, phone) VALUES
  (1, 'Andi', 'andi@example.com', '081200000001'),
  (2, 'Budi', 'budi@example.com', '081200000002'),
  (3, 'Cici', 'cici@example.com', '081200000003');

-- -----------------------------------------------------
-- Bills
-- -----------------------------------------------------
INSERT INTO bills (id, owner_id, title, share_code, tax_amount, service_amount, discount_amount, status) VALUES
  (1, 1, 'Makan di Warung',  'ABC123', 10000, 0, 0, 'open'),
  (2, 2, 'Nongkrong di Kafe', 'XYZ789', 13400, 0, 0, 'open');

-- -----------------------------------------------------
-- Participants
-- Bill 1: Andi, Budi, Cici (semua punya akun)
-- Bill 2: Budi (punya akun), Dina dan Eka (tamu, tanpa akun)
-- -----------------------------------------------------
INSERT INTO participants (id, bill_id, user_id, display_name) VALUES
  (1, 1, 1,    'Andi'),
  (2, 1, 2,    'Budi'),
  (3, 1, 3,    'Cici'),
  (4, 2, 2,    'Budi'),
  (5, 2, NULL, 'Dina'),
  (6, 2, NULL, 'Eka');

-- -----------------------------------------------------
-- Bill items
-- -----------------------------------------------------
INSERT INTO bill_items (id, bill_id, name, price, qty) VALUES
  (1, 1, 'Nasi Goreng',    25000, 1),
  (2, 1, 'Es Teh',          5000, 3),
  (3, 2, 'Kopi Susu',      22000, 2),
  (4, 2, 'Croissant',      30000, 1),
  (5, 2, 'Kentang Goreng', 30000, 1),
  (6, 2, 'Matcha Latte',   30000, 1);

-- -----------------------------------------------------
-- Item shares (siapa menanggung item apa)
-- Bill 1: Nasi Goreng -> Andi; Es Teh -> dibagi Andi, Budi, Cici
-- Bill 2: Kopi Susu -> Budi & Dina; Croissant -> Dina;
--         Kentang Goreng -> dibagi bertiga; Matcha Latte -> Eka
-- -----------------------------------------------------
INSERT INTO item_shares (item_id, participant_id, units) VALUES
  (1, 1, 1),
  (2, 1, 1), (2, 2, 1), (2, 3, 1),
  (3, 4, 1), (3, 5, 1),
  (4, 5, 1),
  (5, 4, 1), (5, 5, 1), (5, 6, 1),
  (6, 6, 1);

-- -----------------------------------------------------
-- Payments (siapa yang nalangin)
-- Bill 1: total 40.000 + pajak 10.000 = 50.000, dibayar Andi
-- Bill 2: total 134.000 + pajak 13.400 = 147.400, dibayar Budi
-- -----------------------------------------------------
INSERT INTO payments (id, bill_id, paid_by, amount) VALUES
  (1, 1, 1, 50000),
  (2, 2, 4, 147400);

-- -----------------------------------------------------
-- Settlements (utang antar peserta)
-- Pajak dibagi proporsional dengan subtotal masing-masing orang
-- -----------------------------------------------------
INSERT INTO settlements (id, bill_id, from_id, to_id, amount, is_paid, paid_at) VALUES
  (1, 1, 2, 1,  6250, FALSE, NULL),                    -- Budi -> Andi (belum lunas)
  (2, 1, 3, 1,  6250, TRUE,  '2026-12-01 20:30:00'),   -- Cici -> Andi (sudah lunas)
  (3, 2, 5, 4, 68200, FALSE, NULL),                    -- Dina -> Budi
  (4, 2, 6, 4, 44000, FALSE, NULL);                    -- Eka  -> Budi

-- =====================================================
-- Query untuk mengecek hasil (hapus tanda -- lalu jalankan)
-- Subtotal per orang untuk satu bill (ganti angka 1 dengan id bill):
--
-- SELECT p.display_name,
--        SUM(i.price * i.qty * s.units / t.total_units) AS subtotal
-- FROM item_shares s
-- JOIN bill_items i   ON i.id = s.item_id
-- JOIN participants p ON p.id = s.participant_id
-- JOIN (SELECT item_id, SUM(units) AS total_units
--       FROM item_shares GROUP BY item_id) t ON t.item_id = s.item_id
-- WHERE i.bill_id = 1
-- GROUP BY p.id, p.display_name;
-- =====================================================

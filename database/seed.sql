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
  (1, 'Kinan', 'kinan@mail.com', '081200000001'),
  (2, 'Maira', 'maira@mail.com', '081200000002'),
  (3, 'Malika', 'malika@mail.com', '081200000003');

-- -----------------------------------------------------
-- Bills
-- -----------------------------------------------------
INSERT INTO bills (id, owner_id, title, share_code, tax_amount, service_amount, discount_amount, status) VALUES
  (1, 1, 'Makan BESAAAARRRRRRRRRR',  'ABC123', 10000, 0, 0, 'open'),
  (2, 2, 'Nongkrong di Kafe', 'XYZ789', 13400, 0, 0, 'open');

-- -----------------------------------------------------
-- Participants
-- Bill 1: Kinan, Maira, Malika (semua punya akun)
-- Bill 2: Maira (punya akun), Quintha dan Khansa (tamu, tanpa akun)
-- -----------------------------------------------------
INSERT INTO participants (id, bill_id, user_id, display_name) VALUES
  (1, 1, 1,    'Kinan'),
  (2, 1, 2,    'Maira'),
  (3, 1, 3,    'Malika'),
  (4, 2, 2,    'Maira'),
  (5, 2, NULL, 'Quintha'),
  (6, 2, NULL, 'Khansa');

-- -----------------------------------------------------
-- Bill items
-- -----------------------------------------------------
INSERT INTO bill_items (id, bill_id, name, price, qty) VALUES
  (1, 1, 'Nasi Goreng',    25000, 1),
  (2, 1, 'Es Teh',          5000, 2),
  (3, 2, 'Kopi Susu',      22000, 2),
  (4, 2, 'Croissant',      30000, 1),
  (5, 2, 'Kentang Goreng', 30000, 1),
  (6, 2, 'Matcha Latte',   30000, 1);

-- -----------------------------------------------------
-- Item shares (siapa menanggung item apa)
-- Bill 1: Nasi Goreng -> Kinan; Es Teh -> dibagi Maira, Malika
-- Bill 2: Kopi Susu -> Maira & Quintha; Croissant -> Quintha;
--         Kentang Goreng -> dibagi bertiga; Matcha Latte -> Khansa
-- -----------------------------------------------------
INSERT INTO item_shares (item_id, participant_id, units) VALUES
  (1, 1, 1), -- 1 (nasi goreng), 1 (kinan), 1 (1 porsi)
  (2, 2, 1), (2, 3, 1), -- 2 (es teh), 2 (maira) & 3 (malika), 1 (1 porsi masing-masing)
  (3, 4, 1), (3, 5, 1), -- 3 (kopi susu), 4 (maira) & 5 (quintha), 1 (1 porsi masing-masing)
  (4, 5, 1), -- 4 (croissant), 5 (quintha), 1 (1 porsi)
  (5, 4, 1), (5, 5, 1), (5, 6, 1), -- 5 (kentang goreng), 4 (maira), 5 (quintha), 6 (khansa), 1 (1 porsi masing-masing)
  (6, 6, 1); -- 6 (matcha latte), 6 (khansa), 1 (1 porsi)

-- -----------------------------------------------------
-- Payments (siapa yang nalangin)
-- Bill 1: total 35.000 + pajak 10.000 = 50.000, dibayar Kinan
-- Bill 2: total 134.000 + pajak 13.400 = 147.400, dibayar Maira
-- -----------------------------------------------------
INSERT INTO payments (id, bill_id, paid_by, amount) VALUES
  (1, 1, 1, 50000),
  (2, 2, 4, 147400);

-- -----------------------------------------------------
-- Settlements (utang antar peserta)
-- Pajak dibagi proporsional dengan subtotal masing-masing orang
-- -----------------------------------------------------
INSERT INTO settlements (id, bill_id, from_id, to_id, amount, is_paid, paid_at) VALUES
  (1, 1, 2, 1,  6250, FALSE, NULL),                    -- Maira -> Kinan (belum lunas)
  (2, 1, 3, 1,  6250, TRUE,  '2026-12-01 20:30:00'),   -- Malika -> Kinan (sudah lunas)
  (3, 2, 5, 4, 68200, FALSE, NULL),                    -- Quintha -> Maira
  (4, 2, 6, 4, 44000, FALSE, NULL);                    -- Khansa  -> Maira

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

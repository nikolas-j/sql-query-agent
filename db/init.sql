-- SQL Query Agent Demo Database Initialization
-- Creates schema, tables, seed data, and read-only user

CREATE DATABASE IF NOT EXISTS analytics_demo;
USE analytics_demo;

-- Create tables
CREATE TABLE customers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    country VARCHAR(2) NOT NULL,
    created_at DATETIME NOT NULL,
    INDEX idx_country (country),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    status VARCHAR(20) NOT NULL,
    created_at DATETIME NOT NULL,
    completed_at DATETIME NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(id),
    INDEX idx_customer_id (customer_id),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at),
    INDEX idx_completed_at (completed_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE order_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    product VARCHAR(100) NOT NULL,
    quantity INT NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(id),
    INDEX idx_order_id (order_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Seed customers
INSERT INTO customers (country, created_at) VALUES
('FI', '2025-11-15 10:00:00'),
('SE', '2025-11-20 11:30:00'),
('DE', '2025-12-01 09:15:00'),
('FI', '2025-12-10 14:22:00'),
('US', '2025-12-15 16:45:00'),
('SE', '2026-01-02 08:30:00'),
('DE', '2026-01-05 10:10:00'),
('FI', '2026-01-08 12:00:00'),
('US', '2026-01-12 15:20:00'),
('FI', '2026-01-18 09:50:00'),
('SE', '2026-02-01 11:00:00'),
('DE', '2026-02-05 13:30:00'),
('FI', '2026-02-10 10:45:00'),
('US', '2026-02-14 14:15:00'),
('SE', '2026-03-01 09:00:00'),
('DE', '2026-03-03 11:20:00'),
('FI', '2026-03-05 14:40:00'),
('US', '2026-03-08 16:00:00'),
('FI', '2026-03-12 10:30:00'),
('SE', '2026-03-15 12:50:00');

-- Seed orders for January 2026 (30 orders, 22 completed)
INSERT INTO orders (customer_id, status, created_at, completed_at, total_amount) VALUES
(6, 'completed', '2026-01-02 10:00:00', '2026-01-02 15:30:00', 125.50),
(7, 'completed', '2026-01-03 11:20:00', '2026-01-03 16:45:00', 89.99),
(8, 'completed', '2026-01-04 09:30:00', '2026-01-04 14:20:00', 230.00),
(9, 'completed', '2026-01-05 14:15:00', '2026-01-06 10:00:00', 175.25),
(10, 'completed', '2026-01-06 08:45:00', '2026-01-07 12:30:00', 99.99),
(6, 'completed', '2026-01-08 10:10:00', '2026-01-08 18:00:00', 320.00),
(7, 'completed', '2026-01-09 13:25:00', '2026-01-10 09:15:00', 145.75),
(8, 'completed', '2026-01-10 11:40:00', '2026-01-11 14:50:00', 275.50),
(9, 'completed', '2026-01-12 09:00:00', '2026-01-12 17:30:00', 189.00),
(10, 'completed', '2026-01-13 15:30:00', '2026-01-14 11:20:00', 420.25),
(6, 'completed', '2026-01-15 10:20:00', '2026-01-15 19:00:00', 156.80),
(7, 'completed', '2026-01-16 12:50:00', '2026-01-17 10:30:00', 210.00),
(8, 'completed', '2026-01-18 08:30:00', '2026-01-18 16:15:00', 95.50),
(9, 'completed', '2026-01-19 14:00:00', '2026-01-20 12:00:00', 340.75),
(10, 'completed', '2026-01-20 11:15:00', '2026-01-21 09:45:00', 185.25),
(6, 'completed', '2026-01-22 09:45:00', '2026-01-22 18:30:00', 265.00),
(7, 'completed', '2026-01-23 13:10:00', '2026-01-24 11:00:00', 125.99),
(8, 'completed', '2026-01-24 10:30:00', '2026-01-25 14:20:00', 395.50),
(9, 'completed', '2026-01-26 15:20:00', '2026-01-27 10:10:00', 220.00),
(10, 'completed', '2026-01-27 12:00:00', '2026-01-28 09:30:00', 175.75),
(6, 'completed', '2026-01-28 09:30:00', '2026-01-28 17:45:00', 310.25),
(7, 'completed', '2026-01-29 14:40:00', '2026-01-30 12:20:00', 145.00),
(8, 'cancelled', '2026-01-05 10:00:00', NULL, 150.00),
(9, 'cancelled', '2026-01-10 12:30:00', NULL, 200.00),
(10, 'paid', '2026-01-15 14:00:00', NULL, 180.00),
(6, 'paid', '2026-01-20 09:00:00', NULL, 220.00),
(7, 'created', '2026-01-25 11:30:00', NULL, 95.00),
(8, 'created', '2026-01-28 13:45:00', NULL, 130.00),
(9, 'cancelled', '2026-01-18 15:20:00', NULL, 175.00),
(10, 'paid', '2026-01-30 10:50:00', NULL, 240.00);

-- Seed orders for February 2026 (25 orders, 18 completed)
INSERT INTO orders (customer_id, status, created_at, completed_at, total_amount) VALUES
(11, 'completed', '2026-02-01 10:30:00', '2026-02-01 18:00:00', 135.50),
(12, 'completed', '2026-02-02 12:15:00', '2026-02-03 09:30:00', 285.00),
(13, 'completed', '2026-02-04 09:45:00', '2026-02-04 17:20:00', 195.75),
(14, 'completed', '2026-02-05 14:20:00', '2026-02-06 11:00:00', 420.25),
(11, 'completed', '2026-02-07 11:10:00', '2026-02-08 10:45:00', 165.00),
(12, 'completed', '2026-02-09 13:30:00', '2026-02-10 12:15:00', 310.50),
(13, 'completed', '2026-02-11 10:00:00', '2026-02-11 19:30:00', 225.00),
(14, 'completed', '2026-02-12 15:40:00', '2026-02-13 14:20:00', 175.25),
(11, 'completed', '2026-02-14 09:20:00', '2026-02-14 17:50:00', 390.00),
(12, 'completed', '2026-02-15 12:50:00', '2026-02-16 10:30:00', 205.75),
(13, 'completed', '2026-02-17 11:30:00', '2026-02-18 09:15:00', 155.50),
(14, 'completed', '2026-02-18 14:00:00', '2026-02-19 12:40:00', 275.00),
(11, 'completed', '2026-02-20 10:15:00', '2026-02-20 18:30:00', 345.25),
(12, 'completed', '2026-02-21 13:40:00', '2026-02-22 11:20:00', 185.00),
(13, 'completed', '2026-02-23 09:50:00', '2026-02-23 17:30:00', 240.75),
(14, 'completed', '2026-02-24 15:10:00', '2026-02-25 13:00:00', 195.50),
(11, 'completed', '2026-02-26 11:25:00', '2026-02-27 10:10:00', 425.00),
(12, 'completed', '2026-02-27 14:30:00', '2026-02-28 12:45:00', 165.25),
(13, 'cancelled', '2026-02-08 10:00:00', NULL, 180.00),
(14, 'cancelled', '2026-02-12 13:30:00', NULL, 210.00),
(11, 'paid', '2026-02-18 09:45:00', NULL, 155.00),
(12, 'paid', '2026-02-22 12:20:00', NULL, 190.00),
(13, 'created', '2026-02-25 14:50:00', NULL, 125.00),
(14, 'created', '2026-02-27 11:00:00', NULL, 145.00),
(11, 'paid', '2026-02-28 15:30:00', NULL, 220.00);

-- Seed orders for March 2026 (35 orders, 28 completed)
INSERT INTO orders (customer_id, status, created_at, completed_at, total_amount) VALUES
(15, 'completed', '2026-03-01 10:00:00', '2026-03-01 18:30:00', 245.50),
(16, 'completed', '2026-03-02 11:30:00', '2026-03-03 09:45:00', 325.00),
(17, 'completed', '2026-03-03 09:15:00', '2026-03-03 17:40:00', 185.75),
(18, 'completed', '2026-03-04 14:45:00', '2026-03-05 12:20:00', 410.25),
(19, 'completed', '2026-03-05 12:00:00', '2026-03-06 10:30:00', 195.00),
(20, 'completed', '2026-03-06 13:20:00', '2026-03-07 11:50:00', 285.50),
(15, 'completed', '2026-03-07 10:40:00', '2026-03-07 19:15:00', 235.00),
(16, 'completed', '2026-03-08 15:10:00', '2026-03-09 13:30:00', 365.25),
(17, 'completed', '2026-03-09 11:50:00', '2026-03-10 10:20:00', 215.75),
(18, 'completed', '2026-03-10 14:20:00', '2026-03-11 12:00:00', 475.00),
(19, 'completed', '2026-03-11 09:30:00', '2026-03-11 18:45:00', 195.50),
(20, 'completed', '2026-03-12 12:40:00', '2026-03-13 11:10:00', 340.25),
(15, 'completed', '2026-03-13 10:50:00', '2026-03-14 09:30:00', 225.00),
(16, 'completed', '2026-03-14 15:30:00', '2026-03-15 14:00:00', 385.75),
(17, 'completed', '2026-03-15 11:00:00', '2026-03-15 19:30:00', 265.50),
(18, 'completed', '2026-03-16 14:10:00', '2026-03-17 12:40:00', 295.00),
(19, 'completed', '2026-03-17 10:20:00', '2026-03-18 09:50:00', 175.25),
(20, 'completed', '2026-03-18 13:50:00', '2026-03-19 12:20:00', 420.00),
(15, 'completed', '2026-03-19 11:30:00', '2026-03-20 10:00:00', 310.75),
(16, 'completed', '2026-03-20 15:00:00', '2026-03-21 13:30:00', 245.50),
(17, 'completed', '2026-03-21 10:10:00', '2026-03-21 18:45:00', 355.00),
(18, 'completed', '2026-03-22 14:40:00', '2026-03-23 13:10:00', 205.25),
(19, 'completed', '2026-03-23 11:20:00', '2026-03-24 10:50:00', 275.75),
(20, 'completed', '2026-03-24 13:30:00', '2026-03-25 12:00:00', 395.50),
(15, 'completed', '2026-03-25 10:40:00', '2026-03-25 19:20:00', 225.00),
(16, 'completed', '2026-03-26 15:20:00', '2026-03-27 14:00:00', 465.25),
(17, 'completed', '2026-03-27 11:50:00', '2026-03-28 10:30:00', 315.75),
(18, 'completed', '2026-03-28 14:30:00', '2026-03-29 13:00:00', 185.50),
(19, 'cancelled', '2026-03-10 10:30:00', NULL, 210.00),
(20, 'cancelled', '2026-03-15 13:00:00', NULL, 175.00),
(15, 'paid', '2026-03-20 09:20:00', NULL, 245.00),
(16, 'paid', '2026-03-24 12:40:00', NULL, 190.00),
(17, 'created', '2026-03-27 15:10:00', NULL, 135.00),
(18, 'created', '2026-03-29 11:45:00', NULL, 165.00),
(19, 'paid', '2026-03-30 14:20:00', NULL, 280.00);

-- Seed order_items (sample items for some orders)
INSERT INTO order_items (order_id, product, quantity, unit_price) VALUES
(1, 'Widget Pro', 2, 45.00),
(1, 'Service Fee', 1, 35.50),
(2, 'Gadget Basic', 1, 89.99),
(3, 'Widget Premium', 3, 76.67),
(5, 'Gadget Basic', 1, 99.99),
(10, 'Widget Enterprise', 1, 350.00),
(10, 'Support Package', 1, 70.25),
(15, 'Widget Pro', 3, 61.75),
(20, 'Gadget Premium', 2, 87.50),
(25, 'Service Subscription', 1, 420.25);

-- Create read-only user
CREATE USER IF NOT EXISTS 'readonly_user'@'%' IDENTIFIED BY 'readonly_pass123';
GRANT SELECT ON analytics_demo.* TO 'readonly_user'@'%';
CREATE USER IF NOT EXISTS 'readonly_user'@'localhost' IDENTIFIED BY 'readonly_pass123';
GRANT SELECT ON analytics_demo.* TO 'readonly_user'@'localhost';
FLUSH PRIVILEGES;

-- Verification queries (for manual testing)
-- SELECT COUNT(*) as total_orders FROM orders;
-- SELECT status, COUNT(*) as count FROM orders GROUP BY status;
-- SELECT COUNT(*) as completed_jan FROM orders WHERE status='completed' AND completed_at >= '2026-01-01' AND completed_at < '2026-02-01';
-- SELECT COUNT(*) as completed_mar FROM orders WHERE status='completed' AND completed_at >= '2026-03-01' AND completed_at < '2026-04-01';

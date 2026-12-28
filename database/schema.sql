CREATE DATABASE IF NOT EXISTS laptrack_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE laptrack_db;
CREATE TABLE IF NOT EXISTS devices (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 system_name VARCHAR(120) NOT NULL,
 mac_address VARCHAR(32) NOT NULL,
 device_key VARCHAR(80) NOT NULL UNIQUE,
 is_active BOOLEAN NOT NULL DEFAULT TRUE,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 UNIQUE KEY uq_devices_mac (mac_address)
);
CREATE TABLE IF NOT EXISTS entries (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 device_id BIGINT UNSIGNED NOT NULL,
 in_time DATETIME NOT NULL,
 out_time DATETIME NULL,
 in_source ENUM('web','agent') NOT NULL,
 out_source ENUM('web','agent') NULL,
 CONSTRAINT fk_entries_device FOREIGN KEY (device_id) REFERENCES devices(id),
 INDEX idx_entries_pending (out_time,in_time),
 INDEX idx_entries_device_date (device_id,in_time)
);
CREATE TABLE IF NOT EXISTS alert_log (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 alert_date DATE NOT NULL,
 recipient VARCHAR(255) NOT NULL,
 pending_count INT NOT NULL,
 sent_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE KEY uq_alert_day_recipient (alert_date,recipient)
);

-- Local application account (change the example password before use).
CREATE USER IF NOT EXISTS 'laptrack_user'@'localhost' IDENTIFIED BY 'change-this-password';
GRANT ALL PRIVILEGES ON laptrack_db.* TO 'laptrack_user'@'localhost';
FLUSH PRIVILEGES;

-- =====================================================
-- 门店文件阅读任务管理系统 - MySQL 建表语句
-- 测试数据库: xqytest
-- 字符集: utf8mb4
-- =====================================================

-- 1. 管理员表 (admins)
CREATE TABLE IF NOT EXISTS `admins` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `username` VARCHAR(50) NOT NULL,
    `password` VARCHAR(255) DEFAULT NULL,
    `name` VARCHAR(50) NOT NULL,
    `department` VARCHAR(100) DEFAULT NULL,
    `status` SMALLINT DEFAULT 1,
    `created_by` INT DEFAULT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. 区域表 (regions)
CREATE TABLE IF NOT EXISTS `regions` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `region_code` VARCHAR(20) NOT NULL,
    `region_name` VARCHAR(100) NOT NULL,
    `parent_id` INT DEFAULT NULL,
    `level` SMALLINT DEFAULT 1,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_region_code` (`region_code`),
    KEY `idx_parent_id` (`parent_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. 门店表 (stores)
CREATE TABLE IF NOT EXISTS `stores` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `store_id` VARCHAR(50) NOT NULL,
    `store_code` VARCHAR(20) DEFAULT NULL,
    `store_name` VARCHAR(100) NOT NULL,
    `area_name` VARCHAR(50) DEFAULT NULL,
    `piece_area` VARCHAR(50) DEFAULT NULL,
    `province` VARCHAR(50) DEFAULT NULL,
    `city` VARCHAR(50) DEFAULT NULL,
    `admin_region` VARCHAR(50) DEFAULT NULL,
    `store_address` VARCHAR(500) DEFAULT NULL,
    `store_longitude` FLOAT DEFAULT NULL,
    `store_latitude` FLOAT DEFAULT NULL,
    `store_level` VARCHAR(20) DEFAULT NULL,
    `store_contact` VARCHAR(50) DEFAULT NULL,
    `store_mail` VARCHAR(100) DEFAULT NULL,
    `company_type` SMALLINT DEFAULT 0,
    `main_status` SMALLINT DEFAULT 1,
    `status` SMALLINT DEFAULT 1,
    `region_id` INT DEFAULT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_store_id` (`store_id`),
    KEY `idx_region_id` (`region_id`),
    KEY `idx_area_name` (`area_name`),
    KEY `idx_city` (`city`),
    KEY `idx_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. 员工表 (employees)
CREATE TABLE IF NOT EXISTS `employees` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `employee_no` VARCHAR(20) NOT NULL,
    `name` VARCHAR(50) NOT NULL,
    `post_name` VARCHAR(50) DEFAULT NULL,
    `store_id` INT DEFAULT NULL,
    `status` SMALLINT DEFAULT 1,
    `hire_date` DATE DEFAULT NULL,
    `last_sync_at` VARCHAR(50) DEFAULT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_employee_no` (`employee_no`),
    KEY `idx_store_id` (`store_id`),
    KEY `idx_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. 文件表 (files)
CREATE TABLE IF NOT EXISTS `files` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `name` VARCHAR(200) NOT NULL,
    `original_name` VARCHAR(200) NOT NULL,
    `category` VARCHAR(50) NOT NULL,
    `file_type` VARCHAR(20) NOT NULL,
    `file_size` BIGINT NOT NULL,
    `storage_path` VARCHAR(500) NOT NULL,
    `encryption_key` VARCHAR(100) DEFAULT NULL,
    `status` SMALLINT DEFAULT 1,
    `void_reason` VARCHAR(500) DEFAULT NULL,
    `void_by` INT DEFAULT NULL,
    `void_at` VARCHAR(50) DEFAULT NULL,
    `created_by` INT NOT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY `idx_category` (`category`),
    KEY `idx_status` (`status`),
    KEY `idx_created_by` (`created_by`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. 任务表 (tasks)
CREATE TABLE IF NOT EXISTS `tasks` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `name` VARCHAR(200) NOT NULL,
    `category` VARCHAR(50) NOT NULL,
    `file_id` INT NOT NULL,
    `deadline` DATETIME NOT NULL,
    `status` VARCHAR(20) DEFAULT 'draft',
    `scope_type` VARCHAR(20) DEFAULT NULL,
    `scope_data` JSON DEFAULT NULL,
    `store_count` INT DEFAULT 0,
    `read_count` INT DEFAULT 0,
    `revoke_reason` VARCHAR(500) DEFAULT NULL,
    `revoked_by` INT DEFAULT NULL,
    `revoked_at` DATETIME DEFAULT NULL,
    `published_at` DATETIME DEFAULT NULL,
    `created_by` INT NOT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY `idx_category` (`category`),
    KEY `idx_status` (`status`),
    KEY `idx_file_id` (`file_id`),
    KEY `idx_deadline` (`deadline`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. 任务门店关联表 (task_stores)
CREATE TABLE IF NOT EXISTS `task_stores` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `task_id` INT NOT NULL,
    `store_id` INT NOT NULL,
    `is_read` SMALLINT DEFAULT 0,
    `first_read_at` DATETIME DEFAULT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_task_store` (`task_id`, `store_id`),
    KEY `idx_task_id` (`task_id`),
    KEY `idx_store_id` (`store_id`),
    KEY `idx_is_read` (`is_read`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. 阅读记录表 (reading_records)
CREATE TABLE IF NOT EXISTS `reading_records` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `task_id` INT NOT NULL,
    `file_id` INT NOT NULL,
    `store_id` INT NOT NULL,
    `employee_id` INT NOT NULL,
    `read_type` VARCHAR(20) NOT NULL,
    `read_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `ip_address` VARCHAR(50) DEFAULT NULL,
    `user_agent` VARCHAR(500) DEFAULT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY `idx_task_id` (`task_id`),
    KEY `idx_file_id` (`file_id`),
    KEY `idx_store_id` (`store_id`),
    KEY `idx_employee_id` (`employee_id`),
    KEY `idx_read_at` (`read_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. 员工任务权限表 (employee_task_permissions)
CREATE TABLE IF NOT EXISTS `employee_task_permissions` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `employee_id` INT NOT NULL,
    `task_id` INT NOT NULL,
    `store_id` INT NOT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_employee_task` (`employee_id`, `task_id`),
    KEY `idx_employee_id` (`employee_id`),
    KEY `idx_task_id` (`task_id`),
    KEY `idx_store_id` (`store_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 10. HR同步日志表 (hr_sync_logs)
CREATE TABLE IF NOT EXISTS `hr_sync_logs` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `sync_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `status` VARCHAR(20) NOT NULL,
    `total_count` INT DEFAULT 0,
    `new_count` INT DEFAULT 0,
    `transfer_count` INT DEFAULT 0,
    `resign_count` INT DEFAULT 0,
    `update_count` INT DEFAULT 0,
    `error_message` TEXT DEFAULT NULL,
    `duration` DECIMAL(10,2) DEFAULT 0.00,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY `idx_sync_time` (`sync_time`),
    KEY `idx_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11. 操作日志表 (operation_logs)
CREATE TABLE IF NOT EXISTS `operation_logs` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `operator_id` INT NOT NULL,
    `operator_type` VARCHAR(20) NOT NULL,
    `module` VARCHAR(50) NOT NULL,
    `action` VARCHAR(50) NOT NULL,
    `target_type` VARCHAR(50) DEFAULT NULL,
    `target_id` INT DEFAULT NULL,
    `detail` JSON DEFAULT NULL,
    `ip_address` VARCHAR(50) DEFAULT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY `idx_operator_id` (`operator_id`),
    KEY `idx_operator_type` (`operator_type`),
    KEY `idx_module` (`module`),
    KEY `idx_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
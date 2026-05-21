-- =====================================================
-- 门店文件阅读任务管理系统 - MySQL 建表语句
-- 数据库: doc_reader
-- 字符集: utf8mb4
-- =====================================================

-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS doc_reader
DEFAULT CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE doc_reader;

-- =====================================================
-- 1. 管理员表 (admins)
-- =====================================================
CREATE TABLE `admins` (
    `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `username` VARCHAR(50) NOT NULL COMMENT '账号',
    `password` VARCHAR(255) DEFAULT NULL COMMENT '密码',
    `name` VARCHAR(50) NOT NULL COMMENT '姓名',
    `department` VARCHAR(100) DEFAULT NULL COMMENT '部门',
    `status` SMALLINT DEFAULT 1 COMMENT '状态：1-有效，0-失效',
    `created_by` INT DEFAULT NULL COMMENT '创建人ID',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='管理员表';

-- =====================================================
-- 2. 区域表 (regions)
-- =====================================================
CREATE TABLE `regions` (
    `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `region_code` VARCHAR(20) NOT NULL COMMENT '区域编码',
    `region_name` VARCHAR(100) NOT NULL COMMENT '区域名称',
    `parent_id` INT DEFAULT NULL COMMENT '上级区域ID',
    `level` SMALLINT DEFAULT 1 COMMENT '层级：1-大区，2-片区，3-城市',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_region_code` (`region_code`),
    KEY `idx_parent_id` (`parent_id`),
    CONSTRAINT `fk_regions_parent` FOREIGN KEY (`parent_id`) REFERENCES `regions` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='区域表';

-- =====================================================
-- 3. 门店表 (stores)
-- =====================================================
CREATE TABLE `stores` (
    `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `store_id` VARCHAR(50) NOT NULL COMMENT '门店ID',
    `store_code` VARCHAR(20) DEFAULT NULL COMMENT '门店编码',
    `store_name` VARCHAR(100) NOT NULL COMMENT '门店名称',
    `area_name` VARCHAR(50) DEFAULT NULL COMMENT '大区名称',
    `piece_area` VARCHAR(50) DEFAULT NULL COMMENT '片区名称',
    `province` VARCHAR(50) DEFAULT NULL COMMENT '省份',
    `city` VARCHAR(50) DEFAULT NULL COMMENT '城市',
    `admin_region` VARCHAR(50) DEFAULT NULL COMMENT '行政区',
    `store_address` VARCHAR(500) DEFAULT NULL COMMENT '门店地址',
    `store_longitude` FLOAT DEFAULT NULL COMMENT '经度',
    `store_latitude` FLOAT DEFAULT NULL COMMENT '纬度',
    `store_level` VARCHAR(20) DEFAULT NULL COMMENT '门店等级',
    `store_contact` VARCHAR(50) DEFAULT NULL COMMENT '联系电话',
    `store_mail` VARCHAR(100) DEFAULT NULL COMMENT '门店邮箱',
    `company_type` SMALLINT DEFAULT 0 COMMENT '公司类型：0-热风，1-畹町',
    `main_status` SMALLINT DEFAULT 1 COMMENT '主状态：0-待开业，1-正常，2-已开业',
    `status` SMALLINT DEFAULT 1 COMMENT '状态：1-有效，0-无效',
    `region_id` INT DEFAULT NULL COMMENT '所属区域ID',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_store_id` (`store_id`),
    KEY `idx_region_id` (`region_id`),
    KEY `idx_area_name` (`area_name`),
    KEY `idx_city` (`city`),
    KEY `idx_status` (`status`),
    CONSTRAINT `fk_stores_region` FOREIGN KEY (`region_id`) REFERENCES `regions` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='门店表';

-- =====================================================
-- 4. 员工表 (employees)
-- =====================================================
CREATE TABLE `employees` (
    `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `employee_no` VARCHAR(20) NOT NULL COMMENT '工号',
    `name` VARCHAR(50) NOT NULL COMMENT '姓名',
    `post_name` VARCHAR(50) DEFAULT NULL COMMENT '职位',
    `store_id` INT DEFAULT NULL COMMENT '所属门店ID',
    `status` SMALLINT DEFAULT 1 COMMENT '状态：1-在职，0-离职',
    `hire_date` DATE DEFAULT NULL COMMENT '入职日期',
    `last_sync_at` VARCHAR(50) DEFAULT NULL COMMENT '最后同步时间',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_employee_no` (`employee_no`),
    KEY `idx_store_id` (`store_id`),
    KEY `idx_status` (`status`),
    CONSTRAINT `fk_employees_store` FOREIGN KEY (`store_id`) REFERENCES `stores` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='员工表';

-- =====================================================
-- 5. 文件表 (files)
-- =====================================================
CREATE TABLE `files` (
    `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `name` VARCHAR(200) NOT NULL COMMENT '文件名称',
    `original_name` VARCHAR(200) NOT NULL COMMENT '原始文件名',
    `category` VARCHAR(50) NOT NULL COMMENT '分类：company_policy/product_training/activity_notice',
    `file_type` VARCHAR(20) NOT NULL COMMENT '文件类型：ppt/pptx/pdf/doc/docx',
    `file_size` BIGINT NOT NULL COMMENT '文件大小(字节)',
    `storage_path` VARCHAR(500) NOT NULL COMMENT '存储路径',
    `encryption_key` VARCHAR(100) DEFAULT NULL COMMENT '加密密钥',
    `status` SMALLINT DEFAULT 1 COMMENT '状态：1-有效，2-作废',
    `void_reason` VARCHAR(500) DEFAULT NULL COMMENT '作废原因',
    `void_by` INT DEFAULT NULL COMMENT '作废人ID',
    `void_at` VARCHAR(50) DEFAULT NULL COMMENT '作废时间',
    `created_by` INT NOT NULL COMMENT '创建人ID',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    KEY `idx_category` (`category`),
    KEY `idx_status` (`status`),
    KEY `idx_created_by` (`created_by`),
    KEY `idx_void_by` (`void_by`),
    CONSTRAINT `fk_files_created_by` FOREIGN KEY (`created_by`) REFERENCES `admins` (`id`) ON DELETE RESTRICT,
    CONSTRAINT `fk_files_void_by` FOREIGN KEY (`void_by`) REFERENCES `admins` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='文件表';

-- =====================================================
-- 6. 任务表 (tasks)
-- =====================================================
CREATE TABLE `tasks` (
    `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `name` VARCHAR(200) NOT NULL COMMENT '任务名称',
    `category` VARCHAR(50) NOT NULL COMMENT '分类：company_policy/product_training/activity_notice',
    `file_id` INT NOT NULL COMMENT '关联文件ID',
    `deadline` DATETIME NOT NULL COMMENT '截止时间',
    `status` VARCHAR(20) DEFAULT 'draft' COMMENT '状态：draft/active/expired/revoked/voided',
    `scope_type` VARCHAR(20) DEFAULT NULL COMMENT '下发范围类型：all/store/region',
    `scope_data` JSON DEFAULT NULL COMMENT '下发范围数据',
    `store_count` INT DEFAULT 0 COMMENT '下发门店数',
    `read_count` INT DEFAULT 0 COMMENT '已读门店数',
    `revoke_reason` VARCHAR(500) DEFAULT NULL COMMENT '撤回原因',
    `revoked_by` INT DEFAULT NULL COMMENT '撤回人ID',
    `revoked_at` DATETIME DEFAULT NULL COMMENT '撤回时间',
    `published_at` DATETIME DEFAULT NULL COMMENT '下发时间',
    `created_by` INT NOT NULL COMMENT '创建人ID',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    KEY `idx_category` (`category`),
    KEY `idx_status` (`status`),
    KEY `idx_file_id` (`file_id`),
    KEY `idx_deadline` (`deadline`),
    KEY `idx_created_by` (`created_by`),
    KEY `idx_revoked_by` (`revoked_by`),
    CONSTRAINT `fk_tasks_file` FOREIGN KEY (`file_id`) REFERENCES `files` (`id`) ON DELETE RESTRICT,
    CONSTRAINT `fk_tasks_created_by` FOREIGN KEY (`created_by`) REFERENCES `admins` (`id`) ON DELETE RESTRICT,
    CONSTRAINT `fk_tasks_revoked_by` FOREIGN KEY (`revoked_by`) REFERENCES `admins` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='任务表';

-- =====================================================
-- 7. 任务门店关联表 (task_stores)
-- =====================================================
CREATE TABLE `task_stores` (
    `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `task_id` INT NOT NULL COMMENT '任务ID',
    `store_id` INT NOT NULL COMMENT '门店ID',
    `is_read` SMALLINT DEFAULT 0 COMMENT '是否已读：0-未读，1-已读',
    `first_read_at` DATETIME DEFAULT NULL COMMENT '首次阅读时间',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_task_store` (`task_id`, `store_id`),
    KEY `idx_task_id` (`task_id`),
    KEY `idx_store_id` (`store_id`),
    KEY `idx_is_read` (`is_read`),
    CONSTRAINT `fk_task_stores_task` FOREIGN KEY (`task_id`) REFERENCES `tasks` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_task_stores_store` FOREIGN KEY (`store_id`) REFERENCES `stores` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='任务门店关联表';

-- =====================================================
-- 8. 阅读记录表 (reading_records)
-- =====================================================
CREATE TABLE `reading_records` (
    `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `task_id` INT NOT NULL COMMENT '任务ID',
    `file_id` INT NOT NULL COMMENT '文件ID',
    `store_id` INT NOT NULL COMMENT '门店ID',
    `employee_id` INT NOT NULL COMMENT '员工ID',
    `read_type` VARCHAR(20) NOT NULL COMMENT '阅读类型：preview/download',
    `read_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '阅读时间',
    `ip_address` VARCHAR(50) DEFAULT NULL COMMENT '阅读IP',
    `user_agent` VARCHAR(500) DEFAULT NULL COMMENT '客户端信息',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    KEY `idx_task_id` (`task_id`),
    KEY `idx_file_id` (`file_id`),
    KEY `idx_store_id` (`store_id`),
    KEY `idx_employee_id` (`employee_id`),
    KEY `idx_read_at` (`read_at`),
    CONSTRAINT `fk_reading_records_task` FOREIGN KEY (`task_id`) REFERENCES `tasks` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_reading_records_file` FOREIGN KEY (`file_id`) REFERENCES `files` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_reading_records_store` FOREIGN KEY (`store_id`) REFERENCES `stores` (`id`) ON DELETE RESTRICT,
    CONSTRAINT `fk_reading_records_employee` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='阅读记录表';

-- =====================================================
-- 9. 员工任务权限表 (employee_task_permissions)
-- =====================================================
CREATE TABLE `employee_task_permissions` (
    `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `employee_id` INT NOT NULL COMMENT '员工ID',
    `task_id` INT NOT NULL COMMENT '任务ID',
    `store_id` INT NOT NULL COMMENT '门店ID',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_employee_task` (`employee_id`, `task_id`),
    KEY `idx_employee_id` (`employee_id`),
    KEY `idx_task_id` (`task_id`),
    KEY `idx_store_id` (`store_id`),
    CONSTRAINT `fk_employee_task_permissions_employee` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_employee_task_permissions_task` FOREIGN KEY (`task_id`) REFERENCES `tasks` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_employee_task_permissions_store` FOREIGN KEY (`store_id`) REFERENCES `stores` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='员工任务权限表';

-- =====================================================
-- 10. HR同步日志表 (hr_sync_logs)
-- =====================================================
CREATE TABLE `hr_sync_logs` (
    `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `sync_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '同步时间',
    `status` VARCHAR(20) NOT NULL COMMENT '状态：success/failed',
    `total_count` INT DEFAULT 0 COMMENT '总记录数',
    `new_count` INT DEFAULT 0 COMMENT '新增员工数',
    `transfer_count` INT DEFAULT 0 COMMENT '调店员工数',
    `resign_count` INT DEFAULT 0 COMMENT '离职员工数',
    `update_count` INT DEFAULT 0 COMMENT '信息变更数',
    `error_message` TEXT DEFAULT NULL COMMENT '错误信息',
    `duration` DECIMAL(10,2) DEFAULT 0.00 COMMENT '耗时(秒)',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    KEY `idx_sync_time` (`sync_time`),
    KEY `idx_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='HR同步日志表';

-- =====================================================
-- 11. 操作日志表 (operation_logs)
-- =====================================================
CREATE TABLE `operation_logs` (
    `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `operator_id` INT NOT NULL COMMENT '操作人ID',
    `operator_type` VARCHAR(20) NOT NULL COMMENT '操作人类型：admin/employee/system',
    `module` VARCHAR(50) NOT NULL COMMENT '模块：file/task/admin/hr',
    `action` VARCHAR(50) NOT NULL COMMENT '操作类型',
    `target_type` VARCHAR(50) DEFAULT NULL COMMENT '对象类型',
    `target_id` INT DEFAULT NULL COMMENT '对象ID',
    `detail` JSON DEFAULT NULL COMMENT '操作详情',
    `ip_address` VARCHAR(50) DEFAULT NULL COMMENT '操作IP',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    KEY `idx_operator_id` (`operator_id`),
    KEY `idx_operator_type` (`operator_type`),
    KEY `idx_module` (`module`),
    KEY `idx_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='操作日志表';

-- =====================================================
-- 初始化管理员账号 (密码: hotwind123!@#)
-- =====================================================
-- 注意：管理员账号将在数据迁移时从SQLite导入，此处注释
-- INSERT INTO `admins` (`username`, `password`, `name`, `department`, `status`, `created_by`)
-- VALUES ('admin', '1402449e12dd851b04a183f5e1215e41a5a51125cd090d7f2ba636e82bc847d9', '系统管理员', 'IT部', 1, NULL)
-- ON DUPLICATE KEY UPDATE `password` = VALUES(`password`);

-- =====================================================
-- 创建数据库用户并授权（根据实际情况修改）
-- =====================================================
-- CREATE USER 'doc_reader'@'%' IDENTIFIED BY 'your_password';
-- GRANT ALL PRIVILEGES ON doc_reader.* TO 'doc_reader'@'%';
-- FLUSH PRIVILEGES;
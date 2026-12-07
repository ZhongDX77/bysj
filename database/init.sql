-- ============================================================
-- Dockerfile 自动生成与优化系统 - 数据库初始化脚本
-- 适用于 MySQL 8.0+（小皮面板）
-- 字符集：utf8mb4
-- ============================================================

CREATE DATABASE IF NOT EXISTS `dockerfile_gen`
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE `dockerfile_gen`;

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ----------------------------
-- 用户表
-- ----------------------------
DROP TABLE IF EXISTS `users`;
CREATE TABLE `users` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `username` VARCHAR(64) NOT NULL COMMENT '用户名',
  `password_hash` VARCHAR(255) NOT NULL COMMENT '密码哈希(bcrypt)',
  `email` VARCHAR(128) DEFAULT NULL COMMENT '邮箱',
  `role` VARCHAR(16) NOT NULL DEFAULT 'user' COMMENT '角色: admin/user',
  `is_active` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `last_login_at` DATETIME DEFAULT NULL COMMENT '最后登录时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- ----------------------------
-- 项目表
-- ----------------------------
DROP TABLE IF EXISTS `projects`;
CREATE TABLE `projects` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT NOT NULL COMMENT '所属用户',
  `name` VARCHAR(128) NOT NULL COMMENT '项目名称',
  `description` TEXT COMMENT '项目描述',
  `input_type` VARCHAR(16) NOT NULL DEFAULT 'manual' COMMENT '输入方式: manual/files/repo',
  `project_description` TEXT COMMENT '手动输入的项目描述文本',
  `source_path` VARCHAR(512) DEFAULT NULL COMMENT '上传文件存储路径',
  `repo_url` VARCHAR(512) DEFAULT NULL COMMENT '仓库地址',
  `tech_stack` JSON DEFAULT NULL COMMENT '解析后的技术栈信息',
  `status` VARCHAR(16) NOT NULL DEFAULT 'pending' COMMENT '状态: pending/parsed/generating/generated/failed',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_user` (`user_id`),
  CONSTRAINT `fk_proj_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='项目表';

-- ----------------------------
-- 生成记录表
-- ----------------------------
DROP TABLE IF EXISTS `generations`;
CREATE TABLE `generations` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `project_id` INT NOT NULL COMMENT '所属项目',
  `gen_type` VARCHAR(16) NOT NULL DEFAULT 'dockerfile' COMMENT '生成类型: dockerfile/compose/both',
  `prompt_version` VARCHAR(32) DEFAULT NULL COMMENT '提示词版本',
  `model_name` VARCHAR(64) DEFAULT NULL COMMENT 'LLM 模型',
  `dockerfile_content` TEXT COMMENT '生成的 Dockerfile 内容',
  `compose_content` TEXT COMMENT '生成的 docker-compose.yml 内容',
  `tokens_used` INT DEFAULT NULL COMMENT '消耗 token 数',
  `latency_ms` INT DEFAULT NULL COMMENT '生成耗时(毫秒)',
  `success` VARCHAR(16) NOT NULL DEFAULT 'success' COMMENT 'success/failed',
  `error_message` TEXT,
  `extra` JSON DEFAULT NULL COMMENT '附加信息',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_project` (`project_id`),
  CONSTRAINT `fk_gen_proj` FOREIGN KEY (`project_id`) REFERENCES `projects` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='生成记录表';

-- ----------------------------
-- 优化建议表
-- ----------------------------
DROP TABLE IF EXISTS `optimizations`;
CREATE TABLE `optimizations` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `generation_id` INT NOT NULL COMMENT '所属生成记录',
  `category` VARCHAR(32) NOT NULL COMMENT '类别: layer_cache/size/security/best_practice/runtime',
  `severity` VARCHAR(16) NOT NULL DEFAULT 'info' COMMENT 'info/warning/critical',
  `title` VARCHAR(255) NOT NULL,
  `description` TEXT NOT NULL,
  `before_snippet` TEXT,
  `after_snippet` TEXT,
  `optimized_content` TEXT COMMENT '优化后完整内容',
  `score` FLOAT DEFAULT NULL COMMENT '评分 0-100',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_generation` (`generation_id`),
  CONSTRAINT `fk_opt_gen` FOREIGN KEY (`generation_id`) REFERENCES `generations` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='优化建议表';

-- ----------------------------
-- 测试日志表
-- ----------------------------
DROP TABLE IF EXISTS `test_logs`;
CREATE TABLE `test_logs` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `generation_id` INT NOT NULL COMMENT '所属生成记录',
  `test_type` VARCHAR(16) NOT NULL DEFAULT 'build' COMMENT 'build/run/lint',
  `image_tag` VARCHAR(255) DEFAULT NULL,
  `container_id` VARCHAR(128) DEFAULT NULL,
  `status` VARCHAR(16) NOT NULL DEFAULT 'pending' COMMENT 'pending/running/success/failed/timeout',
  `exit_code` INT DEFAULT NULL,
  `duration_ms` INT DEFAULT NULL,
  `log_output` LONGTEXT COMMENT '构建/运行日志输出',
  `error_message` TEXT,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_generation` (`generation_id`),
  CONSTRAINT `fk_test_gen` FOREIGN KEY (`generation_id`) REFERENCES `generations` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='测试日志表';

-- ----------------------------
-- 操作日志表
-- ----------------------------
DROP TABLE IF EXISTS `operation_logs`;
CREATE TABLE `operation_logs` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT DEFAULT NULL,
  `username` VARCHAR(64) DEFAULT NULL,
  `action` VARCHAR(64) NOT NULL COMMENT '操作类型',
  `resource` VARCHAR(128) DEFAULT NULL COMMENT '操作对象',
  `detail` TEXT,
  `ip` VARCHAR(64) DEFAULT NULL,
  `success` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_user` (`user_id`),
  KEY `idx_action` (`action`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='操作日志表';

SET FOREIGN_KEY_CHECKS = 1;

-- ----------------------------
-- 初始管理员账号
-- 用户名: admin  密码: admin123
-- 密码哈希由后端首次注册生成，此处仅占位，建议启动后通过注册接口创建第一个 admin，
-- 或使用后端脚本 python -c "from app.core.security import hash_password; print(hash_password('admin123'))"
-- 生成后替换下方占位哈希。
-- ----------------------------
-- 示例（bcrypt 哈希，对应明文 admin123，可由后端生成后填入）：
INSERT INTO `users` (`username`, `password_hash`, `email`, `role`, `is_active`)
VALUES ('admin', '$2b$12$0g2h3k4l5m6n7o8p9q0r1s2t3u4v5w6x7y8z9A0B1C2D3E4F5G6H7', 'admin@example.com', 'admin', 1);

-- 说明：上方哈希为占位，无法直接登录。请使用以下任一方式初始化管理员：
-- 方式1（推荐）：后端启动后访问 http://localhost:8000/docs，调用 POST /api/v1/auth/register 注册，
--               然后执行 SQL：UPDATE users SET role='admin' WHERE username='你注册的用户名';
-- 方式2：在 backend 目录运行 python scripts/init_admin.py admin admin123

-- ----------------------------
-- 演示数据（可选）：一个示例 Python Flask 项目
-- ----------------------------
-- 请通过前端或 API 创建项目后自动生成，此处不硬编码以避免外键混乱。

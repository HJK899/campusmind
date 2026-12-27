-- =============================================================
-- CampusMind · 智学众智  建表脚本（MySQL 8.0）
-- 用法：mysql -uroot -p < sql/schema.sql
-- =============================================================
CREATE DATABASE IF NOT EXISTS campusmind DEFAULT CHARACTER SET utf8mb4;
USE campusmind;

CREATE TABLE IF NOT EXISTS `user` (
  id            BIGINT NOT NULL AUTO_INCREMENT,
  username      VARCHAR(64)  NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  nickname      VARCHAR(64)  DEFAULT NULL,
  scene         VARCHAR(32)  DEFAULT NULL COMMENT 'course/postgraduate/contest/english',
  goal          VARCHAR(255) DEFAULT NULL COMMENT '学习目标',
  level         VARCHAR(16)  DEFAULT NULL COMMENT 'beginner/intermediate/advanced',
  created_at    DATETIME     DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_user_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

CREATE TABLE IF NOT EXISTS agent (
  id            BIGINT NOT NULL AUTO_INCREMENT,
  name          VARCHAR(64)  NOT NULL,
  role          VARCHAR(64)  NOT NULL,
  tags          VARCHAR(255) DEFAULT NULL COMMENT '逗号分隔标签',
  description   VARCHAR(500) DEFAULT NULL,
  system_prompt TEXT,
  params        TEXT COMMENT 'JSON: temperature 等',
  enabled       TINYINT      DEFAULT 1,
  sort_no       INT          DEFAULT 0,
  PRIMARY KEY (id),
  UNIQUE KEY uk_agent_role (role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='智能体配置表';

CREATE TABLE IF NOT EXISTS conversation (
  id         BIGINT NOT NULL AUTO_INCREMENT,
  user_id    BIGINT NOT NULL,
  agent_id   BIGINT DEFAULT NULL,
  scene      VARCHAR(32)  DEFAULT NULL,
  title      VARCHAR(128) DEFAULT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_conv_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='会话表';

CREATE TABLE IF NOT EXISTS message (
  id              BIGINT NOT NULL AUTO_INCREMENT,
  conversation_id BIGINT NOT NULL,
  user_id         BIGINT NOT NULL,
  role            VARCHAR(16) NOT NULL COMMENT 'user/assistant/system',
  agent_id        BIGINT      DEFAULT NULL,
  content         TEXT,
  tokens          INT         DEFAULT 0,
  created_at      DATETIME    DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_msg_conv (conversation_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='消息表';

CREATE TABLE IF NOT EXISTS plan (
  id         BIGINT NOT NULL AUTO_INCREMENT,
  user_id    BIGINT       NOT NULL,
  title      VARCHAR(128) NOT NULL,
  milestone  VARCHAR(255) DEFAULT NULL,
  start_date DATE         DEFAULT NULL,
  end_date   DATE         DEFAULT NULL,
  status     VARCHAR(16)  DEFAULT 'active',
  created_at DATETIME     DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_plan_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学习计划表';

CREATE TABLE IF NOT EXISTS plan_task (
  id               BIGINT NOT NULL AUTO_INCREMENT,
  plan_id          BIGINT       NOT NULL,
  content          VARCHAR(255) NOT NULL,
  priority         VARCHAR(16)  DEFAULT 'mid' COMMENT 'high/mid/low',
  estimate_minutes INT          DEFAULT 30,
  due_date         DATE         DEFAULT NULL,
  done             TINYINT      DEFAULT 0,
  created_at       DATETIME     DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_task_plan (plan_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='计划任务表';

CREATE TABLE IF NOT EXISTS wrong_question (
  id              BIGINT NOT NULL AUTO_INCREMENT,
  user_id         BIGINT NOT NULL,
  question        TEXT,
  student_answer  TEXT,
  correct_answer  TEXT,
  error_type      VARCHAR(32)  DEFAULT NULL COMMENT '概念不清/计算失误/思路错误/审题问题',
  knowledge_point VARCHAR(128) DEFAULT NULL,
  mastery         INT          DEFAULT 0 COMMENT '0-100',
  source          VARCHAR(64)  DEFAULT NULL COMMENT 'chat/assessment/contest',
  created_at      DATETIME     DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_wq_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='错题本';

CREATE TABLE IF NOT EXISTS assessment (
  id             BIGINT NOT NULL AUTO_INCREMENT,
  user_id        BIGINT      NOT NULL,
  type           VARCHAR(32) DEFAULT NULL COMMENT 'diagnosis/quiz/mock_interview',
  score          INT         DEFAULT NULL,
  mastery_detail TEXT        COMMENT 'JSON 各维度得分',
  summary        TEXT,
  created_at     DATETIME    DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_as_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='测评记录表';

CREATE TABLE IF NOT EXISTS profile (
  id             BIGINT NOT NULL AUTO_INCREMENT,
  user_id        BIGINT NOT NULL,
  weak_points    TEXT COMMENT 'JSON 数组',
  strength_points TEXT COMMENT 'JSON 数组',
  radar          TEXT COMMENT 'JSON: {concept,logic,compute,express}',
  updated_at     DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_profile_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学生画像表';

-- 阶段 3 加分项：知识库资料（RAG 参考上下文）
CREATE TABLE IF NOT EXISTS knowledge_doc (
  id         BIGINT NOT NULL AUTO_INCREMENT,
  user_id    BIGINT       NOT NULL,
  title      VARCHAR(128) NOT NULL,
  content    TEXT,
  created_at DATETIME     DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_kd_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='知识库资料表';
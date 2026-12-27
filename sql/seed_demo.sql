-- =============================================================
-- CampusMind · 演示账号与示例数据（幂等）
-- 演示账号：demo / 123456
-- 预置：1 条计划、4 条任务（含 1 条已完成）、3 道错题、2 条测评记录、1 份画像
-- 用法：mysql -uroot -p < sql/seed_demo.sql
-- =============================================================
USE campusmind;

INSERT INTO `user` (username, password_hash, nickname, scene, goal, level)
SELECT 'demo', 'pbkdf2_sha256$120000$demox2026$b28e51dfd062b569d71232ae3bdb043df3fc34471b152a7f333e72e4057a2bef',
       '演示同学', 'contest', '准备算法竞赛，掌握常见图论与动态规划', 'intermediate'
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM `user` WHERE username = 'demo');

SET @uid := (SELECT id FROM `user` WHERE username = 'demo');

-- 1 条计划
INSERT INTO plan (user_id, title, milestone, start_date, end_date, status)
SELECT @uid, '算法竞赛冲刺周计划', '7 天攻克图论与动态规划', CURDATE(), DATE_ADD(CURDATE(), INTERVAL 7 DAY), 'active'
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM plan WHERE user_id = @uid AND title = '算法竞赛冲刺周计划');

SET @pid := (SELECT id FROM plan WHERE user_id = @uid AND title = '算法竞赛冲刺周计划' ORDER BY id LIMIT 1);

-- 4 条任务（第 4 条已完成）
INSERT INTO plan_task (plan_id, content, priority, estimate_minutes, due_date, done)
SELECT @pid, '梳理图论核心概念：最短路、最小生成树、拓扑排序', 'high', 40, DATE_ADD(CURDATE(), INTERVAL 1 DAY), 0 FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM plan_task WHERE plan_id = @pid AND content LIKE '梳理图论核心概念%');

INSERT INTO plan_task (plan_id, content, priority, estimate_minutes, due_date, done)
SELECT @pid, '完成 10 道动态规划基础题（背包 + 最长子序列）', 'high', 60, DATE_ADD(CURDATE(), INTERVAL 2 DAY), 0 FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM plan_task WHERE plan_id = @pid AND content LIKE '完成 10 道动态规划基础题%');

INSERT INTO plan_task (plan_id, content, priority, estimate_minutes, due_date, done)
SELECT @pid, '整理 3 张错因卡：概念 / 计算 / 思路各一张', 'mid', 30, DATE_ADD(CURDATE(), INTERVAL 4 DAY), 0 FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM plan_task WHERE plan_id = @pid AND content LIKE '整理 3 张错因卡%');

INSERT INTO plan_task (plan_id, content, priority, estimate_minutes, due_date, done)
SELECT @pid, '限时模拟赛 90 分钟，赛后把错题全部录入错题本', 'mid', 90, DATE_ADD(CURDATE(), INTERVAL 6 DAY), 1 FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM plan_task WHERE plan_id = @pid AND content LIKE '限时模拟赛 90 分钟%');

-- 3 道错题（覆盖三类错因）
INSERT INTO wrong_question (user_id, question, student_answer, correct_answer, error_type, knowledge_point, mastery, source)
SELECT @uid, '0-1 背包一维滚动优化时，为什么容量要倒序遍历？', '正序倒序都可以，只要状态转移写对', '倒序遍历是为了保证每件物品只被选一次；正序会让同一件物品被重复放入', '概念不清', '动态规划', 45, 'contest' FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM wrong_question WHERE user_id = @uid AND knowledge_point = '动态规划');

INSERT INTO wrong_question (user_id, question, student_answer, correct_answer, error_type, knowledge_point, mastery, source)
SELECT @uid, 'Dijkstra 算法可以正确处理带负权边的图吗？', '可以，只要图是连通的就能跑出最短路', '不能。负权边会破坏贪心选择性质，应改用 Bellman-Ford 或 SPFA', '思路错误', '图论', 52, 'contest' FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM wrong_question WHERE user_id = @uid AND knowledge_point = '图论');

INSERT INTO wrong_question (user_id, question, student_answer, correct_answer, error_type, knowledge_point, mastery, source)
SELECT @uid, '计算组合数 C(10,2) 的值。', '90', '45（10×9÷2）', '计算失误', '组合数学', 60, 'contest' FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM wrong_question WHERE user_id = @uid AND knowledge_point = '组合数学');

-- 2 条测评记录
INSERT INTO assessment (user_id, type, score, mastery_detail, summary, created_at)
SELECT @uid, 'diagnosis', 67,
       '{"concept":70,"logic":65,"compute":80,"express":60,"score":67,"correct":3,"total":5}',
       '诊断测评：图论与动态规划是主要薄弱点，计算维度表现较好。', NOW() - INTERVAL 2 DAY
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM assessment WHERE user_id = @uid AND type = 'diagnosis');

INSERT INTO assessment (user_id, type, score, mastery_detail, summary, created_at)
SELECT @uid, 'quiz', 80,
       '{"concept":80,"logic":75,"compute":85,"express":80,"score":80,"correct":4,"total":5}',
       '阶段小测：整体提升明显，动态规划的综合应用还需加强。', NOW() - INTERVAL 1 DAY
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM assessment WHERE user_id = @uid AND type = 'quiz');

-- 1 份画像
INSERT INTO profile (user_id, weak_points, strength_points, radar)
VALUES (@uid, '["动态规划","图论"]', '["计算能力","组合数学"]', '{"concept":68,"logic":62,"compute":78,"express":66}') AS new_row
ON DUPLICATE KEY UPDATE
  weak_points = new_row.weak_points,
  strength_points = new_row.strength_points,
  radar = new_row.radar;
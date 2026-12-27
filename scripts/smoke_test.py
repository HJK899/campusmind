"""CampusMind 端到端冒烟验收脚本（无 Key / mock 模式即可全部通过）。
用法：python scripts/smoke_test.py [base_url]
覆盖：健康检查、401、注册/登录、智能体、多轮对话与自动调度、学习计划与打卡、
      错题归因、测评出题提交、看板聚合、模拟面试 3 轮、知识库 RAG、智能体配置、用户隔离、demo 账号。
"""
import sys
import uuid

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
c = httpx.Client(base_url=BASE, timeout=90)
passed = 0
failed = 0


def check(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
        print("[PASS]", name)
    else:
        failed += 1
        print("[FAIL]", name, str(extra)[:300])


def H(token):
    return {"Authorization": "Bearer " + token}


def main():
    global passed, failed

    # ---------- 1. 健康检查 ----------
    r = c.get("/api/health")
    check("GET /api/health -> 200", r.status_code == 200 and r.json().get("status") == "ok", r.text)

    # ---------- 2. 未登录 / 坏 token 401 ----------
    check("未登录 GET /api/plans -> 401", c.get("/api/plans").status_code == 401)
    check("未登录 GET /api/agents -> 401", c.get("/api/agents").status_code == 401)
    check("坏 token -> 401", c.get("/api/dashboard/summary", headers=H("bad.token.xx")).status_code == 401)

    # ---------- 3. 注册 / 登录 ----------
    suffix = uuid.uuid4().hex[:6]
    uname = "smoke_" + suffix
    body = {
        "username": uname, "password": "123456", "nickname": "冒烟同学",
        "scene": "contest", "goal": "掌握动态规划与图论", "level": "intermediate",
    }
    r = c.post("/api/auth/register", json=body)
    check("POST /api/auth/register -> 200 且含 token+user", r.status_code == 200 and "token" in r.json(), r.text)
    data = r.json() if r.status_code == 200 else {}
    check("注册返回 user 字段齐全",
          {"id", "username", "nickname", "scene", "goal", "level"}.issubset(set(data.get("user", {}).keys())))
    check("重复注册 -> 400", c.post("/api/auth/register", json=body).status_code == 400)
    r = c.post("/api/auth/login", json={"username": uname, "password": "123456"})
    check("POST /api/auth/login -> 200", r.status_code == 200 and r.json().get("token"), r.text)
    check("错误密码登录 -> 400", c.post("/api/auth/login", json={"username": uname, "password": "xxxxxx"}).status_code == 400)
    token = c.post("/api/auth/login", json={"username": uname, "password": "123456"}).json()["token"]

    # ---------- 4. 智能体 ----------
    r = c.get("/api/agents", headers=H(token))
    agents = r.json()
    check("GET /api/agents 返回 >=5 个智能体", r.status_code == 200 and len(agents) >= 5, r.text[:200])
    keys = {"id", "name", "role", "tags", "description", "enabled"}
    check("agents 字段符合契约", all(keys.issubset(a.keys()) for a in agents))
    roles = {a["role"] for a in agents}
    check("5 个内置角色齐全", {"tutor", "coach", "planner", "analyzer", "interviewer"}.issubset(roles), roles)
    coach = next(a for a in agents if a["role"] == "coach")
    tutor = next(a for a in agents if a["role"] == "tutor")

    # ---------- 5. 对话 ----------
    r = c.post("/api/chat", headers=H(token), json={"agent_id": coach["id"], "message": "0-1 背包为什么倒序遍历容量？"})
    check("POST /api/chat（竞赛教练）-> 200", r.status_code == 200, r.text[:300])
    chat = r.json()
    conv_id = chat.get("conversation_id")
    check("chat 出参符合契约", {"conversation_id", "agent", "reply", "actions"}.issubset(chat.keys()))
    check("chat.agent 为竞赛教练", chat.get("agent", {}).get("role") == "coach", chat.get("agent"))
    check("reply 非空", bool(chat.get("reply")))
    check("actions 为三类动作", chat.get("actions") == ["add_wrong", "similar_question", "add_plan"], chat.get("actions"))

    r = c.post("/api/chat", headers=H(token),
               json={"conversation_id": conv_id, "agent_id": coach["id"], "message": "那它的时间复杂度是多少？"})
    check("多轮对话沿用 conversation_id", r.status_code == 200 and r.json().get("conversation_id") == conv_id)

    r = c.post("/api/chat", headers=H(token), json={"message": "帮我规划一下本周的学习计划", "auto_route": True})
    check("自动调度：规划类问题路由到督学规划官", r.status_code == 200 and r.json()["agent"]["role"] == "planner", r.text[:200])
    r = c.post("/api/chat", headers=H(token), json={"message": "帮我看看这道错题错在哪", "auto_route": True})
    check("自动调度：错题类问题路由到错题分析师", r.json().get("agent", {}).get("role") == "analyzer", r.text[:200])

    r = c.get("/api/chat/conversations", headers=H(token))
    check("GET /api/chat/conversations 有记录", r.status_code == 200 and len(r.json()) >= 1)
    r = c.get("/api/chat/history", headers=H(token), params={"conversation_id": conv_id})
    check("GET /api/chat/history 返回 4 条消息", r.status_code == 200 and len(r.json()) >= 4,
          len(r.json()) if r.status_code == 200 else r.text[:200])

    # ---------- 6. 学习计划 ----------
    r = c.post("/api/plans/generate", headers=H(token), json={"goal": "7 天掌握动态规划", "weak_points": ["动态规划"]})
    check("POST /api/plans/generate -> 200", r.status_code == 200, r.text[:300])
    gen = r.json() if r.status_code == 200 else {}
    plan_id, tasks = gen.get("plan_id"), gen.get("tasks", [])
    check("generate 返回 plan_id 与 >=3 条任务", bool(plan_id) and len(tasks) >= 3, len(tasks))
    check("任务字段符合契约",
          all({"id", "content", "priority", "estimate_minutes", "due_date", "done"}.issubset(t.keys()) for t in tasks))

    r = c.post("/api/plans/%s/tasks" % plan_id, headers=H(token),
               json={"content": "复盘本周错题", "priority": "high", "estimate_minutes": 25})
    check("POST /api/plans/{id}/tasks -> 200", r.status_code == 200 and r.json().get("id"), r.text[:200])
    tid = r.json()["id"]

    r = c.post("/api/plans/%s/tasks/%s/checkin" % (plan_id, tid), headers=H(token))
    check("打卡 -> done=1", r.status_code == 200 and r.json().get("done") == 1, r.text[:200])
    r = c.post("/api/plans/%s/tasks/%s/checkin" % (plan_id, tasks[0]["id"]), headers=H(token))
    check("打卡规划官生成的任务 -> done=1", r.status_code == 200 and r.json().get("done") == 1)
    r = c.get("/api/plans", headers=H(token))
    plans = r.json()
    check("GET /api/plans 返回计划与任务", r.status_code == 200 and plans and plans[0]["id"] == plan_id and len(plans[0]["tasks"]) >= 4)
    r = c.post("/api/plans", headers=H(token), json={"title": "手动计划"})
    check("POST /api/plans 手动创建", r.status_code == 200 and r.json().get("title") == "手动计划")

    # ---------- 7. 错题本 ----------
    r = c.post("/api/wrong-questions", headers=H(token), json={
        "question": "Dijkstra 可以处理负权边吗？", "student_answer": "可以，只要连通",
        "correct_answer": "不能，负权边破坏贪心性质", "source": "chat"})
    check("POST /api/wrong-questions -> 200", r.status_code == 200 and r.json().get("id"), r.text[:200])
    qid = r.json().get("id")

    r = c.post("/api/wrong-questions/%s/analyze" % qid, headers=H(token))
    a = r.json() if r.status_code == 200 else {}
    check("归因分析 -> 四类错因之一 + 掌握度 0-100",
          r.status_code == 200 and a.get("error_type") in ("概念不清", "计算失误", "思路错误", "审题问题")
          and 0 <= a.get("mastery", -1) <= 100, r.text[:200])
    check("归因返回 remedy 与 knowledge_point", bool(a.get("remedy")) and bool(a.get("knowledge_point")))
    r = c.get("/api/wrong-questions", headers=H(token))
    check("GET /api/wrong-questions 已回填归因结果",
          r.status_code == 200 and r.json() and r.json()[0].get("error_type") == a.get("error_type"))

    # ---------- 8. 测评 ----------
    r = c.post("/api/assessment/generate", headers=H(token), json={"type": "diagnosis"})
    items = r.json().get("items", []) if r.status_code == 200 else []
    check("测评出题 -> 5 题", r.status_code == 200 and len(items) == 5, r.text[:200])
    check("题目含 id/question/options", all({"id", "question", "options"}.issubset(i.keys()) for i in items))
    answers = [{"item_id": i["id"], "answer": "B"} for i in items]
    r = c.post("/api/assessment/submit", headers=H(token), json={"type": "diagnosis", "answers": answers})
    sub = r.json() if r.status_code == 200 else {}
    check("提交测评 -> score/mastery_detail/summary/updated_profile",
          r.status_code == 200 and {"score", "mastery_detail", "summary", "updated_profile"}.issubset(sub.keys()), r.text[:200])

    # ---------- 9. 看板 ----------
    r = c.get("/api/dashboard/summary", headers=H(token))
    s = r.json() if r.status_code == 200 else {}
    check("看板字段齐全", r.status_code == 200 and {"radar", "trend", "completion_rate", "weak_points", "strength_points"}.issubset(s.keys()))
    check("radar 四维", {"concept", "logic", "compute", "express"}.issubset(s.get("radar", {}).keys()))
    check("trend 7 天且字段正确", len(s.get("trend", [])) == 7 and {"date", "practice", "wrong"}.issubset(s["trend"][0].keys()))
    check("completion_rate > 0（已打卡）", s.get("completion_rate", 0) > 0, s.get("completion_rate"))
    check("看板为真实聚合：近 7 天练习量 > 0", sum(t["practice"] for t in s.get("trend", [])) > 0)

    # ---------- 10. 模拟面试 ----------
    r = c.post("/api/interview/start", headers=H(token), json={"direction": "后端开发"})
    check("面试开局 -> session_id + question", r.status_code == 200 and {"session_id", "question"}.issubset(r.json().keys()), r.text[:200])
    sid = r.json().get("session_id")
    r1 = c.post("/api/interview/evaluate", headers=H(token), json={"session_id": sid, "answer": "B+ 树扇出高、树更矮，适合磁盘页读取，哈希不支持范围查询，红黑树层数太多。"})
    check("第 1 轮回答 -> follow_up", r1.status_code == 200 and "follow_up" in r1.json(), r1.text[:200])
    r2 = c.post("/api/interview/evaluate", headers=H(token), json={"session_id": sid, "answer": "先看监控定位瓶颈，再加缓存、读写分离、索引优化，最后考虑分库分表与限流。"})
    check("第 2 轮回答 -> follow_up", r2.status_code == 200 and "follow_up" in r2.json())
    r3 = c.post("/api/interview/evaluate", headers=H(token), json={"session_id": sid, "answer": "用 Base62 生成短码，Redis 缓存短码到长链的映射，MySQL 存映射关系并加唯一索引。"})
    j3 = r3.json() if r3.status_code == 200 else {}
    check("第 3 轮 -> 四维评分与改进清单",
          r3.status_code == 200 and {"scores", "comment", "improvements"}.issubset(j3.keys())
          and {"accuracy", "logic", "express", "depth"}.issubset(j3.get("scores", {}).keys()), r3.text[:200])
    check("评分均在 0-100", all(0 <= v <= 100 for v in j3.get("scores", {}).values()))

    # ---------- 11. 知识库 RAG ----------
    r = c.post("/api/knowledge", headers=H(token), json={
        "title": "DP 笔记", "content": "0-1 背包一维滚动优化时，容量必须倒序遍历，这样每个物品只会被使用一次。"})
    check("知识库入库", r.status_code == 200 and r.json().get("id"), r.text[:200])
    r = c.post("/api/chat", headers=H(token), json={"agent_id": tutor["id"], "message": "0-1 背包一维滚动优化时容量为什么要倒序遍历？"})
    check("RAG：答疑引用知识库", r.status_code == 200 and "DP 笔记" in r.json().get("reply", ""), r.json().get("reply", "")[-120:])

    # ---------- 12. 智能体配置（阶段 3） ----------
    r = c.post("/api/agents", headers=H(token), json={
        "name": "手写批改官", "role": "grader_" + suffix, "tags": "批改,反馈",
        "description": "批改练习", "system_prompt": "你是批改老师", "enabled": 1, "sort_no": 50})
    check("新增智能体", r.status_code == 200 and r.json().get("id"), r.text[:200])
    new_id = r.json().get("id")
    r = c.put("/api/agents/%s" % new_id, headers=H(token), json={"enabled": 0, "tags": "停用测试"})
    check("编辑智能体（停用）", r.status_code == 200 and r.json().get("enabled") == 0, r.text[:200])
    r = c.get("/api/agents", headers=H(token))
    check("停用后不出现在广场列表", all(a["id"] != new_id for a in r.json()))

    # ---------- 13. 用户隔离 ----------
    r = c.post("/api/auth/register", json={
        "username": "smoke2_" + suffix, "password": "123456", "nickname": "另一个同学",
        "scene": "course", "goal": "期末复习", "level": "beginner"})
    token2 = r.json().get("token") if r.status_code == 200 else ""
    check("第二个用户注册成功", bool(token2), r.text[:200])
    r = c.get("/api/plans", headers=H(token2))
    check("隔离：新用户看不到他人计划", r.status_code == 200 and r.json() == [])
    r = c.get("/api/wrong-questions", headers=H(token2))
    check("隔离：新用户看不到他人错题", r.status_code == 200 and r.json() == [])
    check("隔离：他人打卡 -> 404", c.post("/api/plans/%s/tasks/%s/checkin" % (plan_id, tid), headers=H(token2)).status_code == 404)
    check("隔离：他人错题分析 -> 404", c.post("/api/wrong-questions/%s/analyze" % qid, headers=H(token2)).status_code == 404)
    check("隔离：他人会话历史 -> 404",
          c.get("/api/chat/history", headers=H(token2), params={"conversation_id": conv_id}).status_code == 404)

    # ---------- 14. demo 演示账号（可选） ----------
    r = c.post("/api/auth/login", json={"username": "demo", "password": "123456"})
    if r.status_code == 200:
        dt = r.json()["token"]
        s2 = c.get("/api/dashboard/summary", headers=H(dt)).json()
        pl = c.get("/api/plans", headers=H(dt)).json()
        wq = c.get("/api/wrong-questions", headers=H(dt)).json()
        check("演示账号 demo 登录成功且有示例数据（计划 + >=3 错题）",
              bool(pl) and len(wq) >= 3, "plans=%s wq=%s" % (len(pl), len(wq)))
    else:
        print("[SKIP] demo 账号未导入（先执行 sql/seed_demo.sql）")

    print("\n==== 冒烟结果：PASS %s / FAIL %s ====" % (passed, failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
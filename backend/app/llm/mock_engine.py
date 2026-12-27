"""无 Key / 降级时的结构化 mock 引擎：让整条链路在离线模式也能给出有内容的回答。"""
import re
from datetime import date, timedelta

from .prompts import LEVEL_NAMES, SCENE_NAMES

TOPIC_HINTS = [
    (r"动态规划|dp|背包|状态转移|子序列", "动态规划"),
    (r"图|最短路|dijkstra|并查集|拓扑", "图论"),
    (r"树|二叉树|遍历|堆", "树与二叉树"),
    (r"链表|栈|队列|哈希|数组", "线性结构"),
    (r"排序|二分|查找|复杂度", "算法基础"),
    (r"概率|期望|分布", "概率统计"),
    (r"积分|导数|极限|微分", "高等数学"),
    (r"矩阵|行列式|向量|线性", "线性代数"),
    (r"阅读|作文|翻译|单词|语法|english", "英语"),
    (r"进程|线程|并发|操作系统|内存", "操作系统"),
    (r"tcp|http|网络|协议", "计算机网络"),
    (r"索引|事务|sql|数据库", "数据库"),
]


def guess_topic(text: str) -> str:
    t = text or ""
    for pattern, topic in TOPIC_HINTS:
        if re.search(pattern, t, re.I):
            return topic
    return "核心概念"


def _clip(text: str, n: int = 42) -> str:
    s = (text or "").strip().replace("\n", " ")
    return s[:n] + ("…" if len(s) > n else "")


def tutor_reply(message: str, ctx: dict = None) -> str:
    ctx = ctx or {}
    topic = guess_topic(message)
    return (
        f"【思路引导】你的问题是“{_clip(message)}”。先别急着套公式：圈出已知量与所求量，"
        f"再判断它属于「{topic}」里的哪一类模型——这一步决定后面用哪条定理或哪种方法。\n"
        f"【分步解析】① 把条件翻译成符号或状态；② 写出关键关系式（或状态转移）；"
        f"③ 代入化简并检查边界（0、空值、下标越界）；④ 用一个小例子代回验算。\n"
        f"【小结】① 先定性再定量，先建模再计算；② 每一步都要说得出依据；③ 算完回代验算一次。\n"
        f"【巩固题】把原题中的一个条件改成相反情形（如把“存在”改成“任意”，或把 n 扩大 10 倍），"
        f"请写出新的思路与关键一步（只给题，不给答案）。"
    )


def coach_reply(message: str, ctx: dict = None) -> str:
    topic = guess_topic(message)
    return (
        f"【题意分析】先把题目抽象成「{topic}」上的模型：{_clip(message)}。重点看数据范围，"
        f"它决定你能用的复杂度上限。\n"
        f"【算法选型】n ≤ 2000 时优先 O(n²) 的 DP/枚举+预处理；n ≥ 1e5 时考虑贪心、二分、单调栈或图论最短路。\n"
        f"【复杂度】时间 O(n²)、空间 O(n)（滚动数组）；边界：空输入、单元素、全相等、全逆序。\n"
        f"【易错点】初始化漏 0 号状态、答案是全局最优却只取末项、溢出没开 long long、下标从 1 还是 0 开始。\n"
        f"【变式题】在相同场景下加一个限制（如“至多删除 k 个元素”或“必须选连续区间”），"
        f"请写出新的状态定义与转移方程，并说明为什么仍然成立。"
    )


def planner_reply(message: str, ctx: dict = None) -> str:
    ctx = ctx or {}
    goal = ctx.get("goal") or _clip(message, 24)
    weak = ctx.get("weak_points") or ["核心薄弱点"]
    return (
        f"【目标拆解】围绕目标「{goal}」，按“先补薄弱、再刷专题、每周复盘”的节奏：\n"
        f"1. 今天：整理错题本中「{weak[0] if weak else '核心薄弱点'}」相关错题，弄懂 2 道典型题；\n"
        f"2. 本周：完成该专题 10 道题，每道错题都写下错因；\n"
        f"3. 周末：限时小测 20 分钟，提交测评后回看看板雷达的变化。\n"
        f"点下方「加入计划」可把任务一键写入学习计划。"
    )


def analyzer_reply(message: str, ctx: dict = None) -> str:
    topic = guess_topic(message)
    return (
        f"【错因归因】从作答看，问题出在解题路径的第一步：没先确认题目考查的知识点与限制词。\n"
        f"【知识点】{topic}\n【掌握度】55 / 100\n"
        f"【补救动作】回看该知识点的定义 + 1 个例题，再做 3 道同类题，并把每道题的错因写在旁边。"
    )


def interviewer_reply(message: str, ctx: dict = None) -> str:
    return "请用 1 分钟介绍你做过的最有挑战的一个项目或题目，重点说明你的思路、取舍与复盘。"


REPLIERS = {
    "tutor": tutor_reply,
    "coach": coach_reply,
    "planner": planner_reply,
    "analyzer": analyzer_reply,
    "interviewer": interviewer_reply,
}


def mock_reply(role: str, message: str, ctx: dict = None) -> str:
    return (REPLIERS.get(role) or tutor_reply)(message, ctx)


# ---------- 规划官结构化输出 ----------
def mock_plan_payload(goal: str, weak_points=None) -> dict:
    weak = [w for w in (weak_points or []) if w] or ["薄弱知识点"]
    today = date.today()
    tasks = [
        {"content": f"梳理「{weak[0]}」的定义与 2 道典型例题", "priority": "high", "estimate_minutes": 40,
         "due_date": str(today + timedelta(days=1))},
        {"content": "完成专题基础题 10 道，错题全部录入错题本", "priority": "high", "estimate_minutes": 60,
         "due_date": str(today + timedelta(days=2))},
        {"content": "整理 3 张错因卡：概念 / 计算 / 思路各一张", "priority": "mid", "estimate_minutes": 30,
         "due_date": str(today + timedelta(days=4))},
        {"content": "限时小测 20 分钟并提交测评，观察能力雷达变化", "priority": "mid", "estimate_minutes": 30,
         "due_date": str(today + timedelta(days=5))},
        {"content": "周末复盘：重做本周全部错题并口述解题步骤", "priority": "low", "estimate_minutes": 40,
         "due_date": str(today + timedelta(days=7))},
    ]
    return {
        "milestone": f"7 天专项提升：{_clip(goal, 20) or '夯实基础'}",
        "start_date": str(today),
        "end_date": str(today + timedelta(days=7)),
        "tasks": tasks,
    }


# ---------- 错题分析师结构化输出 ----------
REMEDY = {
    "概念不清": "回归教材定义与 1 个例题，再用自己的话复述该概念，并完成 2 道概念辨析题。",
    "计算失误": "把本题逐步重算并写出验算过程；之后每道计算题留 30 秒检查符号、进位与单位。",
    "思路错误": "先写三行分析：题目条件 → 目标 → 可用模型，再对照标准解法第一步找差距。",
    "审题问题": "用笔圈出题干中的限制词（至少/至多/不正确/单位），先复述题意再动笔。",
}


def mock_analyze_payload(question: str, student_answer: str, correct_answer: str) -> dict:
    ans = (student_answer or "").strip()
    joined = f"{ans} {question or ''}"
    if not ans:
        error_type = "思路错误"
    elif re.search(r"粗心|算错|计算|符号|进位|抄错", joined):
        error_type = "计算失误"
    elif re.search(r"没看清|看错|审题|漏看|没注意|以为是", joined):
        error_type = "审题问题"
    elif re.search(r"概念|定义|公式记错|不理解|不知道", joined):
        error_type = "概念不清"
    elif re.search(r"不会|没思路|不知道怎么写|蒙", joined):
        error_type = "思路错误"
    else:
        error_type = "思路错误"
    knowledge_point = guess_topic(question)
    mastery = 40 if not ans else 55
    return {
        "error_type": error_type,
        "knowledge_point": knowledge_point,
        "mastery": mastery,
        "remedy": REMEDY[error_type],
    }


# ---------- 模拟面试 ----------
INTERVIEW_BANK = {
    "后端开发": [
        "请讲讲 MySQL 索引为什么常用 B+ 树，而不是红黑树或哈希表？",
        "场景题：接口 QPS 从 100 涨到 1 万，你会从哪些层面排查与优化？",
        "请设计一个短链服务，说明表结构与缓存策略。",
    ],
    "算法": [
        "说说你对动态规划里“状态定义”的理解，并举一个你熟悉的例子。",
        "为什么快排最坏是 O(n²)？工程中怎么避免？",
        "给定一个无序数组，如何在线性时间内找出第 k 大的元素？",
    ],
    "前端开发": [
        "说说浏览器从输入 URL 到页面渲染完成的关键步骤。",
        "长列表渲染卡顿，你会怎么优化？",
        "谈谈闭包与内存泄漏的关系。",
    ],
    "考研复试": [
        "请用一分钟介绍你的本科学习与竞赛/科研经历。",
        "你为什么选择我们学校与这个方向？",
        "谈谈你读过的一篇论文或做过的一个项目，你最大的收获是什么？",
    ],
}
DIRECTIONS = list(INTERVIEW_BANK.keys())


def mock_interview_question(direction: str, idx: int) -> str:
    bank = INTERVIEW_BANK.get(direction) or INTERVIEW_BANK["后端开发"]
    return bank[idx % len(bank)]


def mock_interview_scores(direction: str, history) -> dict:
    answers = [str(item.get("answer", "")) for item in history]
    n = max(1, len(answers))
    avg_len = sum(len(a) for a in answers) / n
    base = max(45, min(92, 55 + int(avg_len / 8)))
    scores = {
        "accuracy": int(base),
        "logic": int(max(40, base - 2)),
        "express": int(min(95, base + 3)),
        "depth": int(max(40, base - 5)),
    }
    comment = (
        f"整体作答平均约 {int(avg_len)} 字，知识点能落地，逻辑主线清楚；"
        f"方向「{direction}」上深度追问的展开还可以更具体（给场景、给数据、给取舍）。"
    )
    improvements = [
        "每题先用一句话给结论，再用 2–3 点展开，避免铺垫过长。",
        "举例子时带上规模、指标与取舍，例如“QPS 1 万时先加缓存再读写分离”。",
        "被追问时主动说出边界与反例，体现思考深度。",
    ]
    return {"scores": scores, "comment": comment, "improvements": improvements}


# ---------- 测评题库 ----------
QUESTION_BANK = [
    {"topic": "线性结构", "dim": "concept", "question": "下列关于栈和队列的说法，正确的是？",
     "options": ["A. 栈是先进先出", "B. 队列是后进先出", "C. 栈是后进先出，队列是先进先出", "D. 栈和队列都不能用数组实现"], "answer": "C"},
    {"topic": "操作系统", "dim": "concept", "question": "进程与线程的主要区别是？",
     "options": ["A. 线程拥有独立地址空间", "B. 同一进程内的线程共享地址空间", "C. 进程不能并发执行", "D. 线程不能并发执行"], "answer": "B"},
    {"topic": "计算机网络", "dim": "concept", "question": "TCP 三次握手第二次握手的主要作用是？",
     "options": ["A. 客户端发起连接请求", "B. 服务端确认并同步自己的序号", "C. 释放连接", "D. 开始传输数据"], "answer": "B"},
    {"topic": "数据库", "dim": "concept", "question": "事务 ACID 特性中的“I”指的是？",
     "options": ["A. 原子性", "B. 一致性", "C. 隔离性", "D. 持久性"], "answer": "C"},
    {"topic": "高等数学", "dim": "compute", "question": "极限 lim(x→0) sinx / x 的值是？",
     "options": ["A. 0", "B. 1", "C. ∞", "D. 不存在"], "answer": "B"},
    {"topic": "概率统计", "dim": "compute", "question": "掷一枚均匀硬币 3 次，恰好出现 2 次正面的概率是？",
     "options": ["A. 1/8", "B. 3/8", "C. 1/2", "D. 3/4"], "answer": "B"},
    {"topic": "高等数学", "dim": "compute", "question": "设 f(x) = x²，则 f'(2) = ?",
     "options": ["A. 2", "B. 4", "C. 8", "D. 0"], "answer": "B"},
    {"topic": "线性代数", "dim": "concept", "question": "3 阶单位矩阵的行列式 |I| 等于？",
     "options": ["A. 0", "B. 1", "C. 3", "D. -1"], "answer": "B"},
    {"topic": "算法基础", "dim": "logic", "question": "在长度为 n 的有序数组上做二分查找，时间复杂度是？",
     "options": ["A. O(1)", "B. O(log n)", "C. O(n)", "D. O(n log n)"], "answer": "B"},
    {"topic": "动态规划", "dim": "logic", "question": "0-1 背包（物品数 n、容量 W）的朴素二维 DP 时间复杂度是？",
     "options": ["A. O(nW)", "B. O(n + W)", "C. O(n²)", "D. O(W log n)"], "answer": "A"},
    {"topic": "英语", "dim": "express", "question": "与 “consistent with” 意思最接近的短语是？",
     "options": ["A. in line with", "B. contrary to", "C. independent of", "D. superior to"], "answer": "A"},
    {"topic": "英语", "dim": "express", "question": "Not until he finished the experiment ___ he realize his mistake.",
     "options": ["A. he did", "B. did he", "C. he had", "D. had he"], "answer": "B"},
]


def pick_questions(weak_points, n: int = 5):
    """按薄弱点优先选题，返回 (公开题面, 答案映射)。"""
    weak = [str(w) for w in (weak_points or [])]
    ordered = sorted(
        QUESTION_BANK,
        key=lambda q: 0 if any(w and (w in q["topic"] or q["topic"] in w) for w in weak) else 1,
    )
    picked = ordered[:n]
    items = []
    answer_key = {}
    for i, q in enumerate(picked, start=1):
        items.append({"id": i, "question": q["question"], "options": q["options"]})
        answer_key[i] = {"answer": q["answer"], "dim": q["dim"], "topic": q["topic"]}
    return items, answer_key


def scene_label(scene: str) -> str:
    return SCENE_NAMES.get(scene, scene or "课程学习")


def level_label(level: str) -> str:
    return LEVEL_NAMES.get(level, level or "中级")
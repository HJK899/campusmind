# CampusMind · 智学众智

> 多智能体协同的大学生 AI 学习与竞赛备战平台（方向 1 + 方向 2）  
> 5 个分工明确的智能体 + 1 位调度官，跑通 **建档 → 诊断 → 规划 → 答疑 → 测评 → 复盘** 闭环。

---

## 1. 功能一览（阶段 1 + 阶段 2 + 阶段 3 全量交付）

| 模块 | 说明 |
| --- | --- |
| 注册 / 登录 | 轻量 JWT；密码 PBKDF2 哈希入库；注册时选场景（课程 / 考研 / 竞赛 / 英语）+ 目标 + 水平 |
| 智能体广场 | 5 个智能体卡片（角色名 / 标签 / 职责 / 启用状态），「自动调度官」一键接管 |
| 对话工作台 | 多轮上下文（最近 10 条）、切换智能体、自动调度、回复下方动作：加入错题 / 来道同类题 / 加入计划 |
| 学习计划 | 计划 + 任务（优先级 / 预计时长 / 截止日 / 打卡）；「让规划官生成计划」一键生成 7 天任务 |
| 错题本 | 录入、列表、归因分析（四类错因 + 知识点 + 掌握度 0–100 + 补救动作） |
| 能力测评 | 按薄弱点优先出题（5 题/轮）、提交批改、回写画像与雷达 |
| 数据看板 | ECharts 能力雷达（概念/逻辑/计算/表达）、近 7 天练习量与错题趋势、计划完成率（后端聚合） |
| 模拟面试 | 开局抽题 → 连续追问 3 轮 → 四维评分（准确性/逻辑性/表达/深度）雷达 + 改进清单 |
| 知识资料库（RAG） | 资料文本入库，答疑时按相似度检索并作为参考上下文，回答标注出处 |
| 智能体配置 | 新增 / 编辑智能体（名称、标签、系统 Prompt、职责、启用状态、温度、排序） |

> **无 Key 也能跑**：`LLM_API_KEY` 为空时全链路自动走 mock 引擎（含结构化任务、归因、评分、题库），页面不白屏、流程可点通；填入阿里云百炼 Key 后同一套接口自动切到真实模型（OpenAI 兼容协议，纯 HTTP，无 GPU、不训练模型）。

---

## 2. 技术栈

| 层 | 选型 | 说明 |
| --- | --- | --- |
| 后端 | Python 3.10+、FastAPI、Uvicorn、Pydantic v2 | RESTful API |
| 数据库 | MySQL 8.0 | SQLAlchemy 2.0（PyMySQL 驱动） |
| 前端 | 原生 HTML + CSS + JS、ECharts 5.5.1 | 无需构建打包；本地 vendor + CDN 双保险 |
| 大模型 | 阿里云百炼（OpenAI 兼容 `/chat/completions`） | `LLM_API_KEY` 走环境变量，失败重试 1 次后降级 |
| 认证 | PyJWT（HS256，24h 过期） | 个人数据全部按 `user_id` 隔离 |

---

## 3. 目录结构

```
campusmind/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI 入口：路由、CORS、静态托管、启动自动建表+播种智能体
│   │   ├── config.py          # 环境变量（DB / LLM / JWT）
│   │   ├── database.py        # 引擎、会话、ensure_database、init_db
│   │   ├── models.py          # 9 张业务表 + knowledge_doc
│   │   ├── schemas.py         # Pydantic 请求/响应模型
│   │   ├── deps.py            # get_current_user（Bearer Token）
│   │   ├── llm/
│   │   │   ├── gateway.py     # 统一 LLM 网关（重试 + 降级为 None）
│   │   │   ├── prompts.py     # 5 套系统 Prompt 模板 + 占位符填充 + 初始智能体
│   │   │   └── mock_engine.py # 无 Key 的结构化 mock（答疑/规划/归因/题库/面试）
│   │   ├── agents/
│   │   │   ├── registry.py    # 读 agent 表：list / get_agent / get_agent_by_role
│   │   │   └── router.py      # 调度官 route_intent / coordinate / fill_agent_prompt
│   │   ├── services/          # auth / chat / plan / wrongq / assessment / dashboard / interview / knowledge / profile
│   │   └── routers/           # auth / agents / chat / plans / wrongq / assessment / dashboard / interview / knowledge
│   ├── requirements.txt
│   ├── .env.example
│   ├── run.sh / run.bat
├── frontend/
│   ├── index.html             # 首页：登录/注册 + 场景四选一
│   ├── plaza.html             # 智能体广场
│   ├── workspace.html         # 对话工作台
│   ├── plan.html              # 学习计划
│   ├── wrongbook.html         # 错题本
│   ├── assessment.html        # 能力测评
│   ├── dashboard.html         # 数据看板
│   ├── interview.html         # 模拟面试
│   ├── knowledge.html         # 知识资料库（RAG）
│   ├── admin.html             # 智能体配置
│   └── assets/
│       ├── css/style.css
│       └── js/api.js、common.js、pages/*.js、vendor/echarts.min.js
├── sql/
│   ├── schema.sql             # 建表 DDL（10 张表）
│   ├── seed_agents.sql        # 5 个初始智能体（幂等）
│   └── seed_demo.sql          # demo/123456 与示例数据（幂等）
├── scripts/
│   ├── init_db.bat / init_db.sh   # 一键导入 schema + seed
│   └── smoke_test.py          # 端到端冒烟验收脚本（接口 + 隔离 + 401）
├── start.bat / start.sh       # 一键启动（装依赖 + 起服务 + 打开浏览器）
└── README.md
```

---

## 4. 快速开始

### 4.1 环境要求

- Python 3.10+（本机 3.13 已验证）
- MySQL 8.0+ 已启动（本机 8.4 已验证），**有可用的账号口令**

### 4.2 配置

```bash
cp backend/.env.example backend/.env      # Windows: copy backend\.env.example backend\.env
```

编辑 `backend/.env`：

```ini
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=你的MySQL口令           # 本机演示环境 root 无口令，留空即可
DB_NAME=campusmind
LLM_API_BASE=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_API_KEY=                        # 留空 = mock 模式；填入百炼 Key = 真实大模型
LLM_MODEL=qwen-plus
JWT_SECRET=自己改一个随机串
```

### 4.3 建库建表（二选一）

- **自动（推荐）**：后端第一次启动时会自动 `CREATE DATABASE`、`CREATE TABLE`，并在 `agent` 表为空时写入 5 个初始智能体。
- **手动**（顺带导入演示数据）：`scripts/init_db.bat`（Windows）或 `bash scripts/init_db.sh`，等价于依次执行：

```bash
mysql -uroot -p < sql/schema.sql
mysql -uroot -p < sql/seed_agents.sql
mysql -uroot -p < sql/seed_demo.sql
```

### 4.4 启动

- **Windows**：双击根目录 `start.bat`
- **Linux / macOS / Git Bash**：`bash start.sh`
- 或手动：

```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

打开 <http://localhost:8000/>（前端由 FastAPI 静态托管；接口文档见 <http://localhost:8000/docs>）。

### 4.5 演示账号

| 用户名 | 密码 | 说明 |
| --- | --- | --- |
| `demo` | `123456` | `sql/seed_demo.sql` 预置：竞赛场景、1 条计划、4 条任务（含 1 条已完成）、3 道错题、2 条测评、1 份画像 |

---

## 5. 现场走查脚本（答辩演示顺序）

1. 登录 `demo / 123456` → 顶部展示场景「算法竞赛 / 中级」，首页/画像带出目标与薄弱点。
2. 广场点「竞赛教练」→ 工作台问一道 DP 题（如「0-1 背包为什么倒序遍历容量？」），看到【题意分析】…【变式题】。
3. 回复下方点「加入错题本」→ 去错题本点「归因分析」→ 出现错因标签 + 知识点 + 掌握度 + 补救动作。
4. 计划页点「让规划官生成计划」→ 生成 7 天任务清单 → 勾选一条任务打卡，完成率更新。
5. 打开数据看板：能力雷达（概念/逻辑/计算/表达）、近 7 天练习量与错题趋势、完成率（全部来自后端聚合）。
6. （可选）模拟面试走一轮 3 问 → 四维评分雷达 + 改进清单。
7. （可选）知识资料库粘贴一段笔记 → 回工作台提问 → 回答标注「已参考你的知识库：《标题》」。
8. （可选）智能体配置页新增或停用一个智能体 → 广场列表随之变化。

---

## 6. 接口契约（路径与字段固定）

### 6.1 认证

| 方法 | 路径 | 入参 | 出参 |
| --- | --- | --- | --- |
| POST | `/api/auth/register` | `{username, password, nickname, scene, goal, level}` | `{token, user:{id, username, nickname, scene, goal, level}}` |
| POST | `/api/auth/login` | `{username, password}` | 同上 |

### 6.2 智能体

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/agents` | `[{id, name, role, tags, description, enabled}]`（仅启用） |
| GET | `/api/agents/all` | 含停用 + `system_prompt / params / sort_no / temperature`（配置页用） |
| GET / POST / PUT | `/api/agents/{id}` · `/api/agents` | 查看详情 / 新增 / 编辑（阶段 3 配置页） |

### 6.3 对话

| 方法 | 路径 | 入参 → 出参 |
| --- | --- | --- |
| POST | `/api/chat` | `{conversation_id?, agent_id?, message, auto_route?}` → `{conversation_id, agent:{id,name,role}, reply, actions:["add_wrong","similar_question","add_plan"]}` |
| GET | `/api/chat/conversations` | 最近 20 条会话（工作台恢复历史用） |
| GET | `/api/chat/history?conversation_id=` | 会话消息列表 |

### 6.4 计划与任务

| 方法 | 路径 | 入参 → 出参 |
| --- | --- | --- |
| GET | `/api/plans` | `[{id, title, milestone, start_date, end_date, status, tasks:[{id,content,priority,estimate_minutes,due_date,done}]}]` |
| POST | `/api/plans` | `{title, milestone, start_date, end_date}` → `{id, ...}` |
| POST | `/api/plans/{id}/tasks` | `{content, priority, estimate_minutes, due_date}` → `{id, ...}` |
| POST | `/api/plans/{id}/tasks/{tid}/checkin` | → `{id, done}`（0/1 切换） |
| POST | `/api/plans/generate` | `{goal, weak_points}` → `{plan_id, tasks:[...]}` |

### 6.5 错题本

| 方法 | 路径 | 入参 → 出参 |
| --- | --- | --- |
| GET | `/api/wrong-questions` | `[{id, question, student_answer, correct_answer, error_type, knowledge_point, mastery, source, created_at}]` |
| POST | `/api/wrong-questions` | `{question, student_answer, correct_answer, source}` → `{id, ...}` |
| POST | `/api/wrong-questions/{id}/analyze` | → `{id, error_type, knowledge_point, mastery, remedy}` |

### 6.6 测评

| 方法 | 路径 | 入参 → 出参 |
| --- | --- | --- |
| POST | `/api/assessment/generate` | `{type:"diagnosis"|"quiz"}` → `{items:[{id, question, options?}]}` |
| POST | `/api/assessment/submit` | `{type, answers:[{item_id, answer}]}` → `{score, mastery_detail, summary, updated_profile}` |

### 6.7 看板

`GET /api/dashboard/summary` → `{radar:{concept,logic,compute,express}, trend:[{date, practice, wrong}], completion_rate, weak_points:[], strength_points:[]}`

### 6.8 模拟面试

| 方法 | 路径 | 入参 → 出参 |
| --- | --- | --- |
| POST | `/api/interview/start` | `{direction}` → `{session_id, question}` |
| POST | `/api/interview/evaluate` | `{session_id, answer}` → 进行中 `{follow_up}`；结束 `{scores:{accuracy,logic,express,depth}, comment, improvements}` |
| GET | `/api/interview/directions` | 可选方向列表（前端下拉用） |

### 6.9 知识库（阶段 3）

`GET /api/knowledge`、`POST /api/knowledge {title, content}`、`DELETE /api/knowledge/{id}`

> 未登录访问以上受保护接口一律返回 **401**；跨用户访问他人资源返回 **404**（按 `user_id` 隔离）。

---

## 7. 设计说明（创新点）

- **调度官 transparent orchestration**：`agents/router.py` 先按关键词规则做意图路由（规划→planner、错题→analyzer、面试→interviewer、算法/复杂度→coach、其余→tutor），并支持 `coordinate()` 把上一智能体结论作为下一智能体上下文串联；前端开关「自动调度」即可看到身份卡随问题自动切换。
- **画像驱动的闭环**：每次错题归因（按错因映射到概念/逻辑/计算/表达四维）、测评提交、模拟面试评分都会按权重回写 `profile`，看板雷达/趋势/完成率完全来自数据库聚合，不在前端写死。
- **结构化输出三重兜底**：`JSON 提取 → Pydantic/规则校验 → mock 引擎`，模型输出不合法或服务不可用时绝不 500。
- **无 Key 也有内容**：mock 引擎按 5 个智能体的输出结构生成可读讲稿、7 天任务、四类错因归因、12 题题库（5 个维度）、面试题与四维评分。
- **视觉**：极光玻璃拟态设计系统（暗色 + 渐变光晕 + 毛玻璃卡片），ECharts 暗色主题雷达/折线，失败时自动降级为文字数据。

---

## 8. 常见问题与兜底

| 问题 | 处理 |
| --- | --- |
| 百炼接口跨域 / 地址不通 | 网关集中处理 CORS；`LLM_API_BASE` 以 `.env` 为准，可替换任意 OpenAI 兼容地址 |
| 模型返回非 JSON | `gateway.parse_json` 提取 + 校验失败即回退 mock 空结构，记日志，不返回 500 |
| 上下文过长 | 对话只带最近 10 条历史 |
| 密码明文 | PBKDF2-SHA256（12 万次迭代 + 随机盐）哈希存储，禁止明文入库 |
| 前端 ECharts 加载失败 | 本地 vendor 优先、CDN 兜底；都失败时看板显示「图表组件未加载」并展示文字数据 |
| MySQL 连接失败 | 检查 `backend/.env` 的 DB_* 与 MySQL 服务状态；后端启动日志会打印连接错误 |
| 端口 8000 被占用 | 换端口：`python -m uvicorn app.main:app --port 8010` |

---

## 9. 总验收清单（交付前逐项自检）

- [x] 后端 `uvicorn` 一键启动，数据库连接成功，表与初始数据就位（启动自动建表 + 播种 5 个智能体）
- [x] 第 8 节契约接口全部可访问，字段名一致；未登录访问受保护接口返回 401
- [x] 无 `LLM_API_KEY` 时全链路 mock 可用，页面不白屏（`scripts/smoke_test.py` 全 PASS）
- [x] 5 个智能体在广场可见，切换后对话身份正确
- [x] 对话、任务、错题、测评、画像按 `user_id` 隔离（冒烟脚本含串号校验：他人计划 404）
- [x] 看板图表数据来自后端聚合
- [x] README 含环境要求、建表、启动、演示账号、常见问题
- [x] 代码分文件、路径清晰、注释精简
- [x] 演示账号 `demo / 123456` 与示例数据可导入（`sql/seed_demo.sql`）

---

## 10. 验收命令

```bash
# 1) 启动服务（另开一个终端）
cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# 2) 冒烟验收（注册 → 广场 → 对话 → 计划 → 错题归因 → 测评 → 看板 → 面试 → 隔离 → 401）
python scripts/smoke_test.py
```
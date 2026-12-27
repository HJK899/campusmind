# 把 CampusMind 部署到 GitHub 并变成公网可访问的站点

> 结论先行：**GitHub Pages 跑不了它**（Pages 只能托管静态 HTML/CSS/JS，不能运行 FastAPI 后端、连 MySQL、保管 LLM Key）。
> 正确姿势是两层：**GitHub 存代码（永久可分享）** + **公网服务部署到支持 Python 的托管平台或云服务器**；前端页面由 FastAPI 同端口托管（`http://域名/` 直接出页面），不需要另开 Pages。

---

## 1. 推到 GitHub

本目录已初始化 git 并完成首次 commit（`main` 分支，`.gitignore` 已排除 `backend/.env`、日志与 `__pycache__`，不会带上任何 Key）。

1. 在 GitHub 网页右上角 **New repository** → 仓库名如 `campusmind` → 不勾选 README/.gitignore → Create。
2. 在本目录执行：

```bash
git remote add origin https://github.com/<你的GitHub用户名>/campusmind.git
git push -u origin main
```

- 若这个仓库之前建过且已有提交冲突：`git pull --rebase origin main` 后重推。
- 用 **Personal Access Token** 代替密码（GitHub 已不支持密码推送）：Settings → Developer settings → Personal access tokens → Fine-grained token，选 `Only select repositories: campusmind`，权限 `Contents: Read and write`；推送命令把密码位换成 token：
  ```bash
  git push https://<GitHub用户名>:<TOKEN>@github.com/<GitHub用户名>/campusmind.git main
  ```
  ⚠️ token 等同密码：用完可在 GitHub 吊销，不要写进任何文件。

---

## 2. 公网托管（让网站 24×7 能被别人打开）

应用需要两样东西：**Python Web 服务** + **MySQL**。环境变量清单如下：

| 变量 | 说明 | 示例 |
| --- | --- | --- |
| `DB_HOST` / `DB_PORT` | MySQL 地址与端口 | `xxx.mysql.xxx` / `4000` |
| `DB_USER` / `DB_PASSWORD` | MySQL 账号口令 | — |
| `DB_NAME` | 数据库名 | `campusmind` |
| `DB_SSL` / `DB_SSL_CA` | 托管库强制 TLS 时置 `1`（CA 路径可选） | `1` / 留空 |
| `DB_SSL_VERIFY_CERT` | 是否校验服务端证书，证书链对不上时可置 `0` | `1` |
| `LLM_API_BASE` | 百炼 OpenAI 兼容地址 | `https://dashscope.aliyuncs.com/compatible-mode/v1` |
| `LLM_API_KEY` | 百炼 Key（留空=mock 模式） | `sk-...` |
| `LLM_MODEL` | 模型 | `qwen-plus` |
| `JWT_SECRET` | 线上请改成随机长串 | — |
| `PORT`（可选） | 平台注入的端口，`Dockerfile` 已兼容 | — |

### 方案 A：Render（有免费 Web Service，适合立刻上线演示）

1. Render → **New → Web Service → Build from a Git Repository**，授权并选 `campusmind` 仓库（有 `Dockerfile`，Runtime 会自动识别为 Docker）。
2. 设置上表环境变量；Health Check Path 填 `/api/health`。
3. MySQL：Render 的 MySQL 是付费实例（约 $6/月起）；预算敏感时可先建一个**免费 MySQL 兼容库**（如 TiDB Cloud Serverless 的免费层、Aiven MySQL free plan），把 `DB_HOST` 等填到 Web Service 的环境变量。
4. 数据库建好后，在库里执行 `sql/schema.sql` → `sql/seed_agents.sql` → `sql/seed_demo.sql`（可用平台 SQL 控制台粘贴；`seed_demo.sql` 可选）。
   - 应用启动时会自动建表并播种 5 个智能体（已在无建库权限的托管库上做了兼容），但 `schema.sql` 先跑一遍最稳。
5. 部署完成后访问 `https://<你的服务名>.onrender.com/`，`/api/health` 应显示 `{"status":"ok","llm":"live","model":"qwen-plus"}`（若没配 Key 则为 `mock`）。

**免费层现实**：Render free 服务 15 分钟无请求会自动休眠，下次访问冷启动约 1 分钟；要“一直在线”，用最小付费规格或云服务器。

### 方案 B：云服务器（最稳的“永久在线”，约 ¥10–40/月，学生机更便宜）

阿里云/腾讯云轻量应用服务器（2 GiB 内存够用，Ubuntu 22.04+）：

```bash
sudo apt update && sudo apt install -y docker.io docker-compose-plugin git
git clone https://github.com/<你的用户名>/campusmind.git && cd campusmind
# 写入真实 Key 到终端环境（不落盘到仓库），然后一键启动
export LLM_API_KEY=sk-你的Key
export JWT_SECRET=$(openssl rand -hex 24)
sudo -E docker compose up --build -d
```

- 访问 `http://<服务器公网IP>:8000/`（云厂商安全组/防火墙放行 8000）。
- 想用 80 端口 + 域名 + HTTPS：在服务器上套一层 Caddy/Nginx 反代到 `127.0.0.1:8000`。
- 之后 `git pull && sudo docker compose up --build -d` 即可更新版本。

### 方案 C：GitHub Pages 可以作为“宣传页”（可选）

Pages（不会休眠、免费、永久）只适合放静态内容：可以把 `frontend/` 里的页面当静态展示或用 README 做项目主页；真正带 LLM 对话、要登录、写 MySQL 的功能还是走方案 A/B。

---

## 3. 上线前检查清单

- [ ] 仓库里没有 `backend/.env`、没有 `sk-` 字样（`git grep -n "sk-"` 应为空）
- [ ] 平台环境变量已填 `LLM_API_KEY`、`JWT_SECRET`（随机）、`DB_*`
- [ ] 数据库已导入 `sql/schema.sql`（`seed_agents.sql`、`seed_demo.sql` 视需要）
- [ ] 打开 `/api/health` 确认 `llm` 是 `live` 还是 `mock`、`model` 是否正确
- [ ] 用 `demo / 123456` 或新注册账号登录，发一条对话确认模型回复
- [ ] 记住：免费层的休眠/冷启动不是故障；付费规格或云服务器才谈得上“永久在线”

---

## 4. 本地 Docker 自测（可选，需要本机装了 Docker Desktop）

```bash
cd campusmind
LLM_API_KEY=sk-你的Key docker compose up --build -d
# 打开 http://localhost:8000  →  /api/health 应为 live
```
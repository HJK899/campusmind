"""百炼 Key 连通性自检：发一次最小 chat/completions 请求，确认 Key 可用。

用法：
    1. 在 backend/.env 填 LLM_API_KEY=sk-...（或设置同名环境变量 / DASHSCOPE_API_KEY）
    2. python scripts/llm_check.py
返回码 0 = 可用；1 = 没有 Key；2 = 网络错误；3 = 接口返回非 200（Key 无效/欠费/模型名错误等）。
"""
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / "backend" / ".env")


def main() -> int:
    key = (os.getenv("LLM_API_KEY") or os.getenv("DASHSCOPE_API_KEY") or "").strip()
    base = os.getenv("LLM_API_BASE", "https://dashscope.aliyuncs.com/compatible-mode/v1").rstrip("/")
    model = os.getenv("LLM_MODEL", "qwen-plus")
    if not key or key == "your_bailian_key":
        print("未检测到可用 Key：请在 backend/.env 填写 LLM_API_KEY=sk-...，或设置环境变量 LLM_API_KEY / DASHSCOPE_API_KEY")
        return 1

    print("Key 已读取（长度 %d，前缀 %s），模型 %s，地址 %s" % (len(key), key[:3] + "***", model, base))
    try:
        resp = httpx.post(
            base + "/chat/completions",
            headers={"Authorization": "Bearer " + key},
            json={
                "model": model,
                "messages": [{"role": "user", "content": "请只回复四个字：连接成功"}],
                "max_tokens": 32,
            },
            timeout=40,
        )
    except Exception as exc:  # noqa: BLE001
        print("网络错误：", exc)
        return 2

    if resp.status_code != 200:
        print("HTTP", resp.status_code, resp.text[:300])
        return 3
    data = resp.json()
    content = data["choices"][0]["message"]["content"]
    print("模型回复：", content)
    print("用量：", data.get("usage"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
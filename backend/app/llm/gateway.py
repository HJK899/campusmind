"""统一 LLM 调用网关：OpenAI 兼容协议（阿里云百炼），无 Key 或失败时返回 None 交由 mock 兜底。"""
import json
import logging

import httpx

from ..config import settings

logger = logging.getLogger("campusmind.llm")


async def chat(messages, system_prompt: str, temperature: float = 0.7, max_tokens: int = None):
    """返回模型文本；未配置 Key 或调用失败返回 None（调用方走 mock 降级）。"""
    if not settings.llm_enabled:
        return None
    url = settings.LLM_API_BASE.rstrip("/") + "/chat/completions"
    payload = {
        "model": settings.LLM_MODEL,
        "messages": [{"role": "system", "content": system_prompt}] + list(messages),
        "temperature": float(temperature),
        "max_tokens": int(max_tokens or settings.LLM_MAX_TOKENS),
    }
    headers = {
        "Authorization": f"Bearer {settings.LLM_API_KEY.strip()}",
        "Content-Type": "application/json",
    }
    for attempt in (1, 2):  # 失败重试 1 次
        try:
            async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT) as client:
                resp = await client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                if content:
                    return content
        except Exception as exc:  # noqa: BLE001
            logger.warning("LLM 调用失败（第 %s 次）：%s", attempt, exc)
    return None


def parse_json(text: str):
    """从模型输出中提取第一个完整 JSON 对象；失败返回 None。"""
    if not text:
        return None
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        obj = json.loads(text[start : end + 1])
        return obj if isinstance(obj, dict) else None
    except Exception:  # noqa: BLE001
        return None
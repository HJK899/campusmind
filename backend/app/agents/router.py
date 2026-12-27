"""调度官：意图识别（规则优先）与多智能体串联协同。"""
import re
from typing import List

from ..llm import gateway, mock_engine
from ..llm.prompts import build_prompt, fill_template

INTENT_RULES = [
    ("planner", r"计划|规划|安排|日程|学习路线|每天学|怎么学|复习节奏|打卡"),
    ("analyzer", r"错题|错在哪|为什么错|归因|错因|薄弱点|掌握度"),
    ("interviewer", r"面试|模拟面|追问"),
    ("coach", r"算法|复杂度|题解|dp|动态规划|背包|最短路|并查集|二分|贪心|bfs|dfs|leetcode|刷题|竞赛|图论"),
]


def route_intent(user_message: str) -> str:
    """关键词规则优先，兜底 tutor。"""
    for role, pattern in INTENT_RULES:
        if re.search(pattern, user_message or "", re.I):
            return role
    return "tutor"


async def coordinate(steps: List[str], context: dict) -> List[dict]:
    """按顺序串联多个智能体：上一角色的结论作为下一角色的上下文。"""
    results: List[dict] = []
    context = context or {}
    previous = ""
    for role in steps:
        prompt = build_prompt(role, context)
        if previous:
            prompt += f"\n\n【上一位智能体的结论，请在此基础上继续】\n{previous}"
        user_msg = context.get("message") or "请给出你的分析。"
        content = await gateway.chat([{"role": "user", "content": user_msg}], prompt)
        if not content:
            content = mock_engine.mock_reply(role, user_msg, context)
        results.append({"role": role, "content": content})
        previous = content
    return results


def fill_agent_prompt(agent_prompt: str, ctx: dict) -> str:
    return fill_template(agent_prompt or "", ctx)
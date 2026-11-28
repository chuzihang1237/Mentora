"""Coordinator：意图路由（纯规则，不调 LLM——对应需求「控制流必须确定性」）。

路由表：
- awaiting == intake        → intake（归一化主题 / 解析画像答案）
- awaiting == teach_continue→ 再讲类反馈 → teach，否则 → quiz
- awaiting == grade/review_grade → grade
- awaiting == idle          → 复习 / 报告 命中 → review / report，否则 → intake（新主题）
"""
import re

from .helpers import last_user_text


def route_coordinator(state) -> str:
    awaiting = state.get("awaiting") or ""
    text = last_user_text(state) or ""
    if not awaiting and not state.get("profile"):
        # 新会话第一句：先识别命令意图（复习/看报告对错题本有意义，不需要画像）
        if re.search(r"复习|review", text, re.I):
            return "review"
        if re.search(r"报告|总结|学得怎么样|怎么样了|report", text, re.I):
            return "report"
        return "intake"
    if awaiting == "intake":
        return "intake"
    if awaiting == "teach_continue":
        if re.search(r"再讲|没懂|不明白|听不懂|换|简单|深一点|第\s*\d+\s*步", text):
            return "teach"
        return "quiz"
    if awaiting in ("grade", "review_grade"):
        return "grade"
    # idle
    if re.search(r"复习|review", text, re.I):
        return "review"
    if re.search(r"报告|总结|学得怎么样|怎么样了|report", text, re.I):
        return "report"
    return "intake"


def coordinator_node(state):
    """记录路由决策（画布/调试用），本身不产生内容。"""
    return {"intent": route_coordinator(state)}


def route_intake(state) -> str:
    return "teach" if state.get("profile") else "end"


def route_teach(state) -> str:
    # 首讲自动接出题；重讲后停在反馈循环
    return "quiz" if (state.get("teach_count") or 0) == 1 else "end"


def route_grade(state) -> str:
    return state.get("next_route") or "wrap_up"

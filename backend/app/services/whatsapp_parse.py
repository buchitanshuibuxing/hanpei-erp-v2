"""WhatsApp 聊天导出文件精确解析（whapa/whatstk 格式）→ 按发送人聚合画像。"""
import re

from app.services.smart_parse import parse_leads_from_text

# 兼容两种导出格式：
#   "12/1/23, 10:15 PM - Mohammed: call me +966 50 123 4567"
#   "[23/11/2026, 10:15:22] Mohammed: Hi, looking for ..."
LINE_RE = re.compile(
    r"^\[?(\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?(?:\s*[APap][Mm])?)\]?\s*(?:-\s*)?([^:]+?):\s+(.*)$"
)
SYS_RE = re.compile(r"^(\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4}),?\s+.*-\s+(.*)$")


def parse_whatsapp_export(text: str) -> list[dict]:
    """按发送人聚合消息 → 每人一条画像（综合其所有发言提取联系方式/意向）。"""
    senders: dict[str, list[str]] = {}
    for raw in text.splitlines():
        m = LINE_RE.match(raw.strip())
        if m:
            sender = m.group(3).strip()
            msg = m.group(4).strip()
            if sender and msg:
                senders.setdefault(sender, []).append(msg)
    rows = []
    for sender, msgs in senders.items():
        merged = f"{sender}: " + " | ".join(msgs)
        for r in parse_leads_from_text(merged):
            r["contact_name"] = sender[:48]
            r["company"] = ""
            r["note"] = f"WhatsApp 聚合 {len(msgs)} 条消息"
            r["channel"] = "WHATSAPP"
            rows.append(r)
    return rows

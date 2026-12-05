"""OE 号规范化：忽略空格/横杠/下划线/大小写，保证 2244103050 == 22441-03050。"""
import re


def normalize_oe(value: str) -> str:
    return re.sub(r"[\s\-_]", "", str(value or "")).upper()

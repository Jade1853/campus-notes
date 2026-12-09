"""金额在"元"的文本和"分"的整数之间转换。"""

import re

from ledger.errors import LedgerError

# 只接受阿拉伯数字，避免 \d 放过"２５"这类全角数字。
_AMOUNT_PATTERN = re.compile(r"[0-9]+(?:\.[0-9]{1,2})?")


def parse_amount(text):
    """把"元"的文本解析成"分"的整数。

    金额必须是正数、最多两位小数，否则抛 LedgerError。
    """
    if not _AMOUNT_PATTERN.fullmatch(text):
        raise LedgerError("金额必须是正数，最多两位小数")

    whole, _, fraction = text.partition(".")
    cents = int(whole) * 100 + int(fraction.ljust(2, "0") or "0")
    if cents <= 0:
        raise LedgerError("金额必须大于 0")
    return cents


def format_cents(cents):
    """把"分"的整数格式化成两位小数的"元"文本。"""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100}.{cents % 100:02d}"

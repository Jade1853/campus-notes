"""统计计算，纯函数，不碰数据库。"""


def sum_by_month(records, month):
    """统计某个月的笔数和合计金额。

    month 是 "YYYY-MM"。返回 (笔数, 合计金额分)；
    该月没有记录时返回 (0, 0)。
    """
    matched = [record for record in records if record.date[:7] == month]
    return len(matched), sum(record.amount_cents for record in matched)

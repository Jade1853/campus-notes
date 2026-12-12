"""统计计算，纯函数，不碰数据库。"""


def sum_by_month(records, month):
    """统计某个月的笔数和合计金额。

    month 是 "YYYY-MM"。返回 (笔数, 合计金额分)；
    该月没有记录时返回 (0, 0)。
    """
    matched = [record for record in records if record.date[:7] == month]
    return len(matched), sum(record.amount_cents for record in matched)


def sum_by_category(records, month):
    """统计某个月各分类的合计金额。

    month 是 "YYYY-MM"。返回 dict，分类名 → 合计金额分，按金额从大到小、
    金额相同时按分类名升序排好；该月没有记录时返回空字典。
    """
    totals = {}
    for record in records:
        if record.date[:7] == month:
            totals[record.category] = (
                totals.get(record.category, 0) + record.amount_cents
            )
    # 先排序再构造 dict，利用 dict 的插入顺序保住排序结果。
    return {
        category: amount
        for category, amount in sorted(
            totals.items(), key=lambda item: (-item[1], item[0])
        )
    }

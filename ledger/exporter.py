"""导出 CSV，纯函数，不碰数据库。"""

import csv

from ledger.money import format_cents

_HEADER = ("日期", "分类", "金额(元)", "说明")


def export_csv(records, path, month=None):
    """把记录导出成带 BOM 的 UTF-8 CSV，返回导出的条数。

    给了 month（"YYYY-MM"）只导出该月，否则导出全部。按日期从旧到新排列，
    同一天按记录编号从小到大。目标文件已存在时直接覆盖。
    """
    if month is None:
        selected = list(records)
    else:
        selected = [record for record in records if record.date[:7] == month]
    selected.sort(key=lambda record: (record.date, record.id))

    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(_HEADER)
        for record in selected:
            writer.writerow(
                [
                    record.date,
                    record.category,
                    format_cents(record.amount_cents),
                    record.note,
                ]
            )
    return len(selected)

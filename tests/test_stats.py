from ledger import stats
from ledger.store import Record


def _record(date, amount_cents, category="其他"):
    """造一条记录，只关心统计用到的字段。"""
    return Record(id=0, date=date, category=category, amount_cents=amount_cents, note="")


def test_sum_by_month_sums_only_that_month():
    records = [
        _record("2026-12-01", 1250),
        _record("2026-12-31", 300),
        _record("2026-11-30", 9999),
        _record("2027-01-01", 5000),
    ]

    assert stats.sum_by_month(records, "2026-12") == (2, 1550)


def test_sum_by_month_empty_records():
    assert stats.sum_by_month([], "2026-12") == (0, 0)


def test_sum_by_month_without_records_in_that_month():
    records = [_record("2026-11-30", 100), _record("2027-01-01", 200)]

    assert stats.sum_by_month(records, "2026-12") == (0, 0)

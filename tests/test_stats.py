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


def test_sum_by_category_sums_each_category_in_that_month():
    records = [
        _record("2026-12-02", 1200, "餐饮"),
        _record("2026-12-05", 800, "餐饮"),
        _record("2026-12-06", 3000, "交通"),
        _record("2026-11-30", 9999, "餐饮"),
        _record("2027-01-01", 5000, "购物"),
    ]

    assert stats.sum_by_category(records, "2026-12") == {
        "餐饮": 2000,
        "交通": 3000,
    }


def test_sum_by_category_orders_by_amount_desc_then_category_name():
    records = [
        _record("2026-12-01", 500, "学习"),
        _record("2026-12-02", 3000, "交通"),
        _record("2026-12-03", 3000, "餐饮"),
        _record("2026-12-04", 700, "其他"),
        _record("2026-12-05", 500, "购物"),
    ]

    result = stats.sum_by_category(records, "2026-12")

    # 金额从大到小；金额相同（3000、500 两组）按分类名升序
    assert list(result.items()) == [
        ("交通", 3000),
        ("餐饮", 3000),
        ("其他", 700),
        ("学习", 500),
        ("购物", 500),
    ]


def test_sum_by_category_empty_records():
    assert stats.sum_by_category([], "2026-12") == {}


def test_sum_by_category_without_records_in_that_month():
    records = [_record("2026-11-30", 100, "餐饮"), _record("2027-01-01", 200, "交通")]

    assert stats.sum_by_category(records, "2026-12") == {}

import csv

from ledger import exporter
from ledger.store import Record


def _record(id, date, amount_cents, category="其他", note=""):
    """造一条记录，只关心导出用到的字段。"""
    return Record(
        id=id, date=date, category=category, amount_cents=amount_cents, note=note
    )


def _read_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.reader(handle))


def test_export_writes_header_and_rows_oldest_first(tmp_path):
    path = tmp_path / "out.csv"
    records = [
        _record(3, "2026-12-02", 2000, "餐饮", "午餐"),
        _record(1, "2026-11-30", 1000, "交通", "地铁"),
        _record(2, "2026-12-01", 3050, "学习", "买书"),
    ]

    count = exporter.export_csv(records, path)

    assert count == 3
    assert _read_rows(path) == [
        ["日期", "分类", "金额(元)", "说明"],
        ["2026-11-30", "交通", "10.00", "地铁"],
        ["2026-12-01", "学习", "30.50", "买书"],
        ["2026-12-02", "餐饮", "20.00", "午餐"],
    ]


def test_export_filters_by_month(tmp_path):
    path = tmp_path / "out.csv"
    records = [
        _record(1, "2026-11-30", 1000, "交通", "地铁"),
        _record(2, "2026-12-01", 3050, "学习", "买书"),
        _record(3, "2027-01-01", 500, "其他", "水"),
    ]

    count = exporter.export_csv(records, path, month="2026-12")

    assert count == 1
    assert _read_rows(path) == [
        ["日期", "分类", "金额(元)", "说明"],
        ["2026-12-01", "学习", "30.50", "买书"],
    ]


def test_export_same_day_ordered_by_id_ascending(tmp_path):
    path = tmp_path / "out.csv"
    records = [
        _record(5, "2026-12-01", 300, "其他", "第二"),
        _record(2, "2026-12-01", 100, "其他", "第一"),
        _record(9, "2026-12-01", 200, "其他", "第三"),
    ]

    exporter.export_csv(records, path)

    rows = _read_rows(path)
    assert [row[3] for row in rows[1:]] == ["第一", "第二", "第三"]


def test_export_starts_with_utf8_bom(tmp_path):
    path = tmp_path / "out.csv"

    exporter.export_csv([_record(1, "2026-12-01", 100, "其他", "水")], path)

    with open(path, "rb") as handle:
        assert handle.read(3) == b"\xef\xbb\xbf"


def test_export_overwrites_existing_file(tmp_path):
    path = tmp_path / "out.csv"
    path.write_text("旧内容", encoding="utf-8")

    exporter.export_csv([_record(1, "2026-12-01", 100, "其他", "水")], path)

    assert _read_rows(path) == [
        ["日期", "分类", "金额(元)", "说明"],
        ["2026-12-01", "其他", "1.00", "水"],
    ]


def test_export_with_no_records_writes_only_header(tmp_path):
    path = tmp_path / "out.csv"

    count = exporter.export_csv([], path)

    assert count == 0
    assert _read_rows(path) == [["日期", "分类", "金额(元)", "说明"]]


def test_export_month_without_records_writes_only_header(tmp_path):
    path = tmp_path / "out.csv"
    records = [_record(1, "2026-11-30", 100, "交通", "地铁")]

    count = exporter.export_csv(records, path, month="2026-12")

    assert count == 0
    assert _read_rows(path) == [["日期", "分类", "金额(元)", "说明"]]

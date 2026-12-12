import os
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from ledger import cli, store


def _run(db_path, *argv):
    """带上临时数据库路径调用 cli.main。"""
    return cli.main(["--db", str(db_path), *argv])


def _records(db_path):
    conn = store.connect(db_path)
    try:
        return store.list_all(conn)
    finally:
        conn.close()


def test_add_prints_and_stores_record(tmp_path, capsys):
    db = tmp_path / "ledger.db"

    code = _run(db, "add", "12.5", "午饭", "-c", "餐饮")

    out, err = capsys.readouterr()
    today = date.today().isoformat()
    assert code == 0
    assert err == ""
    assert out == f"已记录 #1：{today} 餐饮 12.50 元 午饭\n"
    record = _records(db)[0]
    assert record.id == 1
    assert record.date == today
    assert record.category == "餐饮"
    assert record.amount_cents == 1250
    assert record.note == "午饭"


def test_add_defaults_category_and_date(tmp_path, capsys):
    db = tmp_path / "ledger.db"

    code = _run(db, "add", "3", "水")

    out, _ = capsys.readouterr()
    assert code == 0
    assert out == f"已记录 #1：{date.today().isoformat()} 其他 3.00 元 水\n"


def test_add_with_given_date(tmp_path, capsys):
    db = tmp_path / "ledger.db"

    code = _run(db, "add", "5.5", "早餐", "-d", "2026-11-30")

    out, _ = capsys.readouterr()
    assert code == 0
    assert out == "已记录 #1：2026-11-30 其他 5.50 元 早餐\n"
    assert _records(db)[0].date == "2026-11-30"


@pytest.mark.parametrize("amount", ["abc", "0", "-1", "1.234", "0.00"])
def test_add_rejects_bad_amount(tmp_path, capsys, amount):
    db = tmp_path / "ledger.db"

    code = _run(db, "add", amount, "午饭")

    out, err = capsys.readouterr()
    assert code == 2
    assert out == ""
    assert err.startswith("错误：")
    assert _records(db) == []


@pytest.mark.parametrize("note", ["", "   "])
def test_add_rejects_empty_note(tmp_path, capsys, note):
    db = tmp_path / "ledger.db"

    code = _run(db, "add", "10", note)

    out, err = capsys.readouterr()
    assert code == 2
    assert out == ""
    assert err.startswith("错误：")
    assert _records(db) == []


@pytest.mark.parametrize(
    "date_text",
    ["", "2026/12/01", "2026-02-30", "2026-13-01", "2026-1-1", "20261201"],
)
def test_add_rejects_bad_date(tmp_path, capsys, date_text):
    db = tmp_path / "ledger.db"

    code = _run(db, "add", "10", "午饭", "-d", date_text)

    out, err = capsys.readouterr()
    assert code == 2
    assert out == ""
    assert err.startswith("错误：")
    assert _records(db) == []


def test_add_without_note_reports_error(tmp_path, capsys):
    db = tmp_path / "ledger.db"

    code = _run(db, "add", "10")

    out, err = capsys.readouterr()
    assert code == 2
    assert out == ""
    assert err.startswith("错误：")


def test_list_prints_newest_first(tmp_path, capsys):
    db = tmp_path / "ledger.db"
    _run(db, "add", "1", "旧", "-c", "交通", "-d", "2026-11-30")
    _run(db, "add", "2", "新一", "-c", "餐饮", "-d", "2026-12-01")
    _run(db, "add", "3", "新二", "-c", "其他", "-d", "2026-12-01")
    capsys.readouterr()

    code = _run(db, "list")

    out, err = capsys.readouterr()
    assert code == 0
    assert err == ""
    assert out == (
        "编号  日期  分类  金额(元)  说明\n"
        "3  2026-12-01  其他  3.00  新二\n"
        "2  2026-12-01  餐饮  2.00  新一\n"
        "1  2026-11-30  交通  1.00  旧\n"
    )


def test_list_shows_at_most_ten_by_default(tmp_path, capsys):
    db = tmp_path / "ledger.db"
    for i in range(1, 13):
        _run(db, "add", str(i), f"第{i}笔", "-d", "2026-12-01")
    capsys.readouterr()

    code = _run(db, "list")

    out, err = capsys.readouterr()
    lines = out.splitlines()
    assert code == 0
    assert err == ""
    assert len(lines) == 11
    assert lines[1].startswith("12  ")
    assert lines[-1].startswith("3  ")


def test_list_respects_limit(tmp_path, capsys):
    db = tmp_path / "ledger.db"
    for i in range(1, 4):
        _run(db, "add", str(i), f"第{i}笔", "-d", "2026-12-0" + str(i))
    capsys.readouterr()

    code = _run(db, "list", "-n", "2")

    out, err = capsys.readouterr()
    assert code == 0
    assert err == ""
    assert out == (
        "编号  日期  分类  金额(元)  说明\n"
        "3  2026-12-03  其他  3.00  第3笔\n"
        "2  2026-12-02  其他  2.00  第2笔\n"
    )


def test_list_empty_database(tmp_path, capsys):
    db = tmp_path / "ledger.db"

    code = _run(db, "list")

    out, err = capsys.readouterr()
    assert code == 0
    assert err == ""
    assert out == "还没有记录。\n"


@pytest.mark.parametrize("limit", ["0", "-3", "abc", "1.5"])
def test_list_rejects_bad_limit(tmp_path, capsys, limit):
    db = tmp_path / "ledger.db"

    code = _run(db, "list", "-n", limit)

    out, err = capsys.readouterr()
    assert code == 2
    assert out == ""
    assert err.startswith("错误：")


def test_stats_prints_total_and_categories(tmp_path, capsys):
    db = tmp_path / "ledger.db"
    _run(db, "add", "20", "聚餐", "-c", "餐饮", "-d", "2026-12-01")
    _run(db, "add", "10", "午饭", "-c", "餐饮", "-d", "2026-12-02")
    _run(db, "add", "60", "买书", "-c", "学习", "-d", "2026-12-03")
    _run(db, "add", "10", "地铁", "-c", "交通", "-d", "2026-11-30")
    capsys.readouterr()

    code = _run(db, "stats", "-m", "2026-12")

    out, err = capsys.readouterr()
    assert code == 0
    assert err == ""
    assert out == (
        "2026-12 共 3 笔，合计 90.00 元\n"
        "学习  60.00 元\n"
        "餐饮  30.00 元\n"
    )


def test_stats_sorts_same_amount_by_category_name(tmp_path, capsys):
    db = tmp_path / "ledger.db"
    _run(db, "add", "5", "打车", "-c", "交通", "-d", "2026-12-01")
    _run(db, "add", "5", "午饭", "-c", "餐饮", "-d", "2026-12-01")
    _run(db, "add", "20", "日用品", "-c", "其他", "-d", "2026-12-01")
    capsys.readouterr()

    code = _run(db, "stats", "-m", "2026-12")

    out, err = capsys.readouterr()
    assert code == 0
    assert err == ""
    assert out == (
        "2026-12 共 3 笔，合计 30.00 元\n"
        "其他  20.00 元\n"
        "交通  5.00 元\n"
        "餐饮  5.00 元\n"
    )


def test_stats_defaults_to_current_month(tmp_path, capsys):
    db = tmp_path / "ledger.db"
    _run(db, "add", "5", "午饭", "-c", "餐饮")
    capsys.readouterr()

    code = _run(db, "stats")

    out, err = capsys.readouterr()
    this_month = date.today().strftime("%Y-%m")
    assert code == 0
    assert err == ""
    assert out == (
        f"{this_month} 共 1 笔，合计 5.00 元\n"
        "餐饮  5.00 元\n"
    )


def test_stats_empty_month(tmp_path, capsys):
    db = tmp_path / "ledger.db"
    _run(db, "add", "5", "午饭", "-c", "餐饮", "-d", "2026-11-30")
    capsys.readouterr()

    code = _run(db, "stats", "-m", "2026-12")

    out, err = capsys.readouterr()
    assert code == 0
    assert err == ""
    assert out == "2026-12 没有记录。\n"


@pytest.mark.parametrize(
    "month", ["", "2026-1", "2026/12", "2026-13", "2026-00", "2026-12-01", "abc"]
)
def test_stats_rejects_bad_month(tmp_path, capsys, month):
    db = tmp_path / "ledger.db"

    code = _run(db, "stats", "-m", month)

    out, err = capsys.readouterr()
    assert code == 2
    assert out == ""
    assert err.startswith("错误：")


def test_ledger_db_env_var_is_used(tmp_path, capsys, monkeypatch):
    db = tmp_path / "from-env.db"
    monkeypatch.setenv("LEDGER_DB", str(db))

    code = cli.main(["add", "1", "环境"])

    capsys.readouterr()
    assert code == 0
    assert len(_records(db)) == 1


def test_db_option_beats_env_var(tmp_path, capsys, monkeypatch):
    env_db = tmp_path / "from-env.db"
    cli_db = tmp_path / "from-cli.db"
    monkeypatch.setenv("LEDGER_DB", str(env_db))

    code = cli.main(["--db", str(cli_db), "add", "1", "命令行"])

    capsys.readouterr()
    assert code == 0
    assert len(_records(cli_db)) == 1
    assert _records(env_db) == []


def test_db_option_after_command(tmp_path, capsys):
    db = tmp_path / "after.db"

    code = cli.main(["add", "1", "选项在后", "--db", str(db)])

    capsys.readouterr()
    assert code == 0
    assert len(_records(db)) == 1


def test_bad_db_path_reports_error(tmp_path, capsys):
    code = cli.main(["--db", str(tmp_path), "add", "1", "坏路径"])

    out, err = capsys.readouterr()
    assert code == 2
    assert out == ""
    assert err.startswith("错误：")


def test_python_m_ledger_entry_point(tmp_path):
    db = tmp_path / "ledger.db"
    root = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    env.pop("LEDGER_DB", None)
    env["PYTHONIOENCODING"] = "utf-8"

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ledger",
            "--db",
            str(db),
            "add",
            "12.5",
            "午饭",
            "-c",
            "餐饮",
        ],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )

    assert result.returncode == 0
    today = date.today().isoformat()
    assert result.stdout == f"已记录 #1：{today} 餐饮 12.50 元 午饭\n"
    assert result.stderr == ""


def _export_rows(path):
    import csv

    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.reader(handle))


def test_export_writes_csv_oldest_first(tmp_path, capsys):
    db = tmp_path / "ledger.db"
    _run(db, "add", "2", "新", "-c", "餐饮", "-d", "2026-12-01")
    _run(db, "add", "1", "旧", "-c", "交通", "-d", "2026-11-30")
    capsys.readouterr()
    out = tmp_path / "out.csv"

    code = _run(db, "export", str(out))

    stdout, err = capsys.readouterr()
    assert code == 0
    assert err == ""
    assert stdout == f"已导出 2 条记录到 {out}\n"
    assert _export_rows(out) == [
        ["日期", "分类", "金额(元)", "说明"],
        ["2026-11-30", "交通", "1.00", "旧"],
        ["2026-12-01", "餐饮", "2.00", "新"],
    ]


def test_export_filters_by_month(tmp_path, capsys):
    db = tmp_path / "ledger.db"
    _run(db, "add", "2", "新", "-c", "餐饮", "-d", "2026-12-01")
    _run(db, "add", "1", "旧", "-c", "交通", "-d", "2026-11-30")
    capsys.readouterr()
    out = tmp_path / "out.csv"

    code = _run(db, "export", str(out), "-m", "2026-12")

    stdout, _ = capsys.readouterr()
    assert code == 0
    assert stdout == f"已导出 1 条记录到 {out}\n"
    assert _export_rows(out) == [
        ["日期", "分类", "金额(元)", "说明"],
        ["2026-12-01", "餐饮", "2.00", "新"],
    ]


def test_export_overwrites_existing_file(tmp_path, capsys):
    db = tmp_path / "ledger.db"
    _run(db, "add", "2", "新", "-c", "餐饮", "-d", "2026-12-01")
    capsys.readouterr()
    out = tmp_path / "out.csv"
    out.write_text("旧内容", encoding="utf-8")

    code = _run(db, "export", str(out))

    capsys.readouterr()
    assert code == 0
    assert _export_rows(out) == [
        ["日期", "分类", "金额(元)", "说明"],
        ["2026-12-01", "餐饮", "2.00", "新"],
    ]


def test_export_db_option_after_command(tmp_path, capsys):
    db = tmp_path / "after.db"
    cli.main(["add", "2", "新", "-d", "2026-12-01", "--db", str(db)])
    out = tmp_path / "out.csv"

    code = cli.main(["export", str(out), "--db", str(db)])

    capsys.readouterr()
    assert code == 0
    assert _export_rows(out) == [
        ["日期", "分类", "金额(元)", "说明"],
        ["2026-12-01", "其他", "2.00", "新"],
    ]


@pytest.mark.parametrize("month", ["2026-13", "2026-00", "2026-1", "2026/12"])
def test_export_rejects_bad_month(tmp_path, capsys, month):
    db = tmp_path / "ledger.db"
    out = tmp_path / "out.csv"

    code = _run(db, "export", str(out), "-m", month)

    stdout, err = capsys.readouterr()
    assert code == 2
    assert stdout == ""
    assert err.startswith("错误：")
    assert not out.exists()

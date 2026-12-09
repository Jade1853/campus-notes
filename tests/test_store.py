import pytest

from ledger import store
from ledger.errors import LedgerError


@pytest.fixture()
def conn(tmp_path):
    connection = store.connect(tmp_path / "ledger.db")
    yield connection
    connection.close()


def test_connect_creates_parent_dirs_and_schema(tmp_path):
    db_path = tmp_path / "nested" / "data" / "ledger.db"

    conn = store.connect(db_path)

    assert db_path.exists()
    tables = {
        row["name"]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )
    }
    assert "records" in tables
    conn.close()


def test_add_persists_record(conn):
    record_id = store.add(conn, 2550, "午饭", category="餐饮", date="2026-12-01")

    records = store.list_all(conn)

    assert record_id == 1
    assert len(records) == 1
    record = records[0]
    assert record.id == 1
    assert record.date == "2026-12-01"
    assert record.category == "餐饮"
    assert record.amount_cents == 2550
    assert record.note == "午饭"


def test_add_defaults_to_other_and_today(conn):
    from datetime import date

    store.add(conn, 100, "文具")

    record = store.list_all(conn)[0]
    assert record.category == "其他"
    assert record.date == date.today().isoformat()


def test_add_rejects_non_positive_amount(conn):
    with pytest.raises(LedgerError):
        store.add(conn, 0, "免费")

    assert store.list_all(conn) == []


def test_list_all_is_date_desc_then_id_desc(conn):
    store.add(conn, 100, "旧", date="2026-11-30")
    first_new_day = store.add(conn, 200, "新一", date="2026-12-01")
    second_new_day = store.add(conn, 300, "新二", date="2026-12-01")

    records = store.list_all(conn)

    assert [r.id for r in records] == [second_new_day, first_new_day, 1]


def test_list_recent_limits_rows(conn):
    for i in range(3):
        store.add(conn, 100 + i, f"第{i}笔", date="2026-12-01")

    records = store.list_recent(conn, 2)

    assert [r.note for r in records] == ["第2笔", "第1笔"]


def test_list_all_reads_every_row(conn):
    for i in range(12):
        store.add(conn, 100, f"第{i}笔", date="2026-12-01")

    assert len(store.list_all(conn)) == 12

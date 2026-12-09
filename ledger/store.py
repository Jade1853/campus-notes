"""所有数据库读写。"""

import sqlite3
from dataclasses import dataclass
from datetime import date as _date
from pathlib import Path

from ledger.errors import LedgerError

_SCHEMA = """
CREATE TABLE IF NOT EXISTS records (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    date         TEXT    NOT NULL,
    category     TEXT    NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    note         TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_records_date_id ON records (date DESC, id DESC);
"""


@dataclass(frozen=True)
class Record:
    """一条记账记录。"""

    id: int
    date: str
    category: str
    amount_cents: int
    note: str


def connect(db_path):
    """打开数据库并确保表已经建好，返回连接。"""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA)
    conn.commit()
    return conn


def add(conn, amount_cents, note, category="其他", date=None):
    """插入一条记录，返回新记录的编号。"""
    if not isinstance(amount_cents, int) or amount_cents <= 0:
        raise LedgerError("金额必须大于 0")
    if date is None:
        date = _date.today().isoformat()

    cursor = conn.execute(
        "INSERT INTO records (date, category, amount_cents, note) VALUES (?, ?, ?, ?)",
        (date, category, amount_cents, note),
    )
    conn.commit()
    return cursor.lastrowid


def list_all(conn):
    """按日期从新到旧返回全部记录，同一天里后记的在前。"""
    rows = conn.execute(
        "SELECT id, date, category, amount_cents, note"
        " FROM records ORDER BY date DESC, id DESC"
    ).fetchall()
    return [Record(*row) for row in rows]


def list_recent(conn, limit):
    """按 list_all 的顺序返回最近 limit 条记录。"""
    rows = conn.execute(
        "SELECT id, date, category, amount_cents, note"
        " FROM records ORDER BY date DESC, id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [Record(*row) for row in rows]

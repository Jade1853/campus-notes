"""命令行参数解析，只负责解析、校验输入和打印。"""

import argparse
import os
import re
import sqlite3
import sys
from datetime import date as _date

from ledger import exporter, stats, store
from ledger.errors import LedgerError
from ledger.money import format_cents, parse_amount

_DATE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_MONTH_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}")


class _Parser(argparse.ArgumentParser):
    """argparse 默认直接退出；改成抛 LedgerError，统一打印"错误："。"""

    def error(self, message):
        raise LedgerError(message)


def _validate_date(text):
    """校验日期是 YYYY-MM-DD 且真实存在，返回原文本。"""
    if not _DATE_PATTERN.fullmatch(text):
        raise LedgerError("日期格式不对，应为 YYYY-MM-DD")
    try:
        _date.fromisoformat(text)
    except ValueError:
        raise LedgerError(f"日期不存在：{text}") from None
    return text


def _validate_month(text):
    """校验月份是 YYYY-MM 且真实存在，返回原文本。"""
    if not _MONTH_PATTERN.fullmatch(text):
        raise LedgerError("月份格式不对，应为 YYYY-MM")
    year, month = (int(part) for part in text.split("-"))
    try:
        _date(year, month, 1)
    except ValueError:
        raise LedgerError(f"月份不存在：{text}") from None
    return text


def _positive_int(text):
    """把 -n 的文本转成正整数，否则抛 argparse 的转换错误。"""
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError("条数必须是正整数") from None
    if value <= 0:
        raise argparse.ArgumentTypeError("条数必须是正整数")
    return value


def _cmd_add(args, conn):
    """处理 add 命令。"""
    if not args.note.strip():
        raise LedgerError("说明不能为空")
    amount_cents = parse_amount(args.amount)
    record_date = (
        _validate_date(args.date)
        if args.date is not None
        else _date.today().isoformat()
    )
    record_id = store.add(
        conn, amount_cents, args.note, category=args.category, date=record_date
    )
    print(
        f"已记录 #{record_id}：{record_date} {args.category}"
        f" {format_cents(amount_cents)} 元 {args.note}"
    )
    return 0


def _cmd_list(args, conn):
    """处理 list 命令。"""
    records = store.list_recent(conn, args.limit)
    if not records:
        print("还没有记录。")
        return 0
    print("编号  日期  分类  金额(元)  说明")
    for record in records:
        print(
            f"{record.id}  {record.date}  {record.category}"
            f"  {format_cents(record.amount_cents)}  {record.note}"
        )
    return 0


def _cmd_stats(args, conn):
    """处理 stats 命令。"""
    month = (
        _validate_month(args.month)
        if args.month is not None
        else _date.today().strftime("%Y-%m")
    )
    records = store.list_all(conn)
    count, total_cents = stats.sum_by_month(records, month)
    if count == 0:
        print(f"{month} 没有记录。")
        return 0
    print(f"{month} 共 {count} 笔，合计 {format_cents(total_cents)} 元")
    for category, amount_cents in stats.sum_by_category(records, month).items():
        print(f"{category}  {format_cents(amount_cents)} 元")
    return 0


def _cmd_export(args, conn):
    """处理 export 命令。"""
    month = _validate_month(args.month) if args.month is not None else None
    records = store.list_all(conn)
    count = exporter.export_csv(records, args.path, month=month)
    print(f"已导出 {count} 条记录到 {args.path}")
    return 0


def _build_parser():
    parser = _Parser(prog="ledger", description="校园记账本")
    parser.add_argument(
        "--db",
        metavar="路径",
        help="数据库文件，默认 ledger.db，也可用环境变量 LEDGER_DB",
    )
    subparsers = parser.add_subparsers(dest="command", required=True, metavar="命令")

    add_parser = subparsers.add_parser("add", help="记一笔")
    add_parser.add_argument("amount", metavar="金额")
    add_parser.add_argument("note", metavar="说明")
    add_parser.add_argument("-c", "--category", default="其他", metavar="分类")
    add_parser.add_argument("-d", "--date", metavar="日期")
    # 也允许 --db 写在子命令后面；默认值设为 SUPPRESS，避免覆盖全局参数。
    add_parser.add_argument("--db", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    add_parser.set_defaults(handler=_cmd_add)

    list_parser = subparsers.add_parser("list", help="查看最近的记录")
    list_parser.add_argument(
        "-n", dest="limit", type=_positive_int, default=10, metavar="条数"
    )
    # 同样允许 --db 写在子命令后面。
    list_parser.add_argument("--db", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    list_parser.set_defaults(handler=_cmd_list)

    stats_parser = subparsers.add_parser("stats", help="按月统计")
    stats_parser.add_argument("-m", "--month", metavar="月份")
    # 同样允许 --db 写在子命令后面。
    stats_parser.add_argument("--db", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    stats_parser.set_defaults(handler=_cmd_stats)

    export_parser = subparsers.add_parser("export", help="导出 CSV")
    export_parser.add_argument("path", metavar="文件路径")
    export_parser.add_argument("-m", "--month", metavar="月份")
    # 同样允许 --db 写在子命令后面。
    export_parser.add_argument("--db", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    export_parser.set_defaults(handler=_cmd_export)
    return parser


def main(argv=None):
    """程序入口，返回退出码。"""
    try:
        args = _build_parser().parse_args(argv)
        db_path = (
            args.db
            if args.db is not None
            else os.environ.get("LEDGER_DB") or "ledger.db"
        )
        conn = store.connect(db_path)
        try:
            return args.handler(args, conn)
        finally:
            conn.close()
    except (LedgerError, OSError, sqlite3.Error) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2

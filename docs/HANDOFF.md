# 交接记录

- 更新时间：2026-12-06 13:10
- 更新者（工具 + 模型）：码道 CLI + 默认模型
- 分支和所基于的提交：`main`，基于 `edb5650`（合并 M3 之后），工作区干净

## 1. 现在做到哪

- `docs/plan.md` 里的三个里程碑全部完成并合并到 `main`：M1（add、list）、M2（stats）、M3（export、README）。
- 版本号是 1.0.0，标签 `v1.0.0` 打在本次提交上。
- 71 个测试全部通过。

## 2. 下一步（按顺序，写到能直接照做）

本期没有剩余任务。如果要继续开发：

1. 先在 `docs/spec.md` 里写清楚新需求，由人确认后再动代码（agent 不要自己改需求）。
2. 在 `docs/plan.md` 里加一个新的里程碑，拆成小任务，每个任务写上验证方法。
3. 从 `main` 开新分支，一次只做一个小任务。

## 3. 怎么验证

- `./.venv/Scripts/python -m pytest -q`：71 个全部通过。
- 手动走一遍：

  ```powershell
  ./.venv/Scripts/python -m ledger --db demo.db add 12.5 午饭 -c 餐饮 -d 2026-12-01
  ./.venv/Scripts/python -m ledger --db demo.db list
  ./.venv/Scripts/python -m ledger --db demo.db stats -m 2026-12
  ./.venv/Scripts/python -m ledger --db demo.db export demo.csv -m 2026-12
  ```

  最后用 Excel 打开 `demo.csv`，中文不能乱码。`demo.db` 和 `demo.csv` 已被 `.gitignore` 忽略，试完删掉即可。

## 4. 已定的决定（不要推翻，有异议先问）

- 金额以"分"为单位存成整数（`ledger/money.py`），不用浮点数。
- 用户输入有误时一律抛 `LedgerError`，由 `cli.main()` 统一打印"错误：…"并返回退出码 2。不要在别处 `sys.exit()`。
- `stats.py` 里只放纯函数，不访问数据库。取数据用 `store.list_all()`，再交给统计函数。
- 日期和月份的校验写法：先 `strptime` 解析，再要求格式化回去和原文完全一致（见 `cli._parse_date()`、`cli._parse_month()`）。这样 `2026-1-5`、`2026-13` 都会被拒绝。
- CSV 用带 BOM 的 UTF-8（Python 里是 `encoding="utf-8-sig"`），否则 Excel 打开中文会乱码。
- `export` 不给月份时导出全部记录，所以只在用户给了 `-m` 时才调用 `_parse_month()`（它在没有输入时会返回本月）。
- 文件写不进去（目录不存在、没有权限）时，把 `OSError` 转成 `LedgerError`，不让程序带着一大段报错退出。

## 5. 试过但不行的路

- `cli._parse_limit()` 最初用 `str.isdigit()` 判断条数是不是正整数：它会放过"²"这类字符，随后 `int()` 转换时程序直接崩溃。已改成先 `int()` 再捕获 `ValueError`。
- `cmd_stats()` 最初用 `args.month or 本月` 取月份，没有校验格式，非法月份被当成"没有记录"。凡是用户输入的日期、月份，都必须经过 `_parse_date()` 或 `_parse_month()`。

## 6. 已知问题

- `list` 没有分页，记录很多时只能靠 `-n` 控制条数。不在本期范围内。
- 没有修改和删除记录的命令，记错了只能直接改数据库。不在本期范围内。

## 7. 待确认的事

- 统计结果要不要显示各分类的占比？`docs/spec.md` 写的是本期不显示，如果想加需要先改需求。

# campus-ledger（校园记账本）

给大学生记日常开销的命令行记账工具，只用 Python 标准库和 SQLite。

## 环境要求

- Python 3
- 运行不需要任何第三方库；只有跑测试才需要 pytest

## 安装

1. 创建虚拟环境：

   ```bash
   python -m venv .venv
   ```

2. 安装测试依赖：

   ```bash
   ./.venv/Scripts/python -m pip install -r requirements-dev.txt
   ```

   > 上面的写法在 PowerShell 和 Git Bash 里都能用；macOS / Linux 把 `Scripts` 换成 `bin`。

## 用法

所有命令都用 `python -m ledger <命令>` 运行。数据默认存在当前目录的 `ledger.db`，可以用全局参数 `--db 路径` 或环境变量 `LEDGER_DB` 指定别的数据库文件（两者都有时 `--db` 优先）。

下面的示例里，`python` 指虚拟环境里的解释器：可以先激活虚拟环境，或直接写成 `./.venv/Scripts/python`（Windows）/ `./.venv/bin/python`（macOS / Linux）。

金额单位是元，最多两位小数；内部以「分」为单位存成整数。

### add：记一笔

```bash
python -m ledger add <金额> <说明> [-c 分类] [-d 日期]
```

分类不填默认为「其他」，日期不填默认为今天。

```bash
$ python -m ledger add 12.5 午饭 -c 餐饮 -d 2026-12-01
已记录 #1：2026-12-01 餐饮 12.50 元 午饭
```

### list：查看记录

```bash
python -m ledger list [-n 条数]
```

按日期从新到旧显示，同一天里后记的排在前面；默认显示 10 条。

```bash
$ python -m ledger list
编号  日期  分类  金额(元)  说明
3  2026-12-02  学习  25.00  买书
2  2026-12-01  交通  3.00  地铁
1  2026-12-01  餐饮  12.50  午饭
```

### stats：按月统计

```bash
python -m ledger stats [-m 月份]
```

月份不填默认为本月；每个分类一行，按金额从大到小排列，金额相同时按分类名排序。

```bash
$ python -m ledger stats -m 2026-12
2026-12 共 3 笔，合计 40.50 元
学习  25.00 元
餐饮  12.50 元
交通  3.00 元
```

### export：导出 CSV

```bash
python -m ledger export <文件路径> [-m 月份]
```

不给月份导出全部记录，给了月份只导出该月；按日期从旧到新排列。文件是带 BOM 的 UTF-8，Excel 直接打开中文不乱码；目标文件已存在时直接覆盖。

```bash
$ python -m ledger export 2026-12.csv -m 2026-12
已导出 3 条记录到 2026-12.csv
```

导出的 `2026-12.csv` 内容：

```csv
日期,分类,金额(元),说明
2026-12-01,餐饮,12.50,午饭
2026-12-01,交通,3.00,地铁
2026-12-02,学习,25.00,买书
```

## 跑测试

```bash
./.venv/Scripts/python -m pytest -q
```

全部通过即成功，当前应显示 `96 passed`。

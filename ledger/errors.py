class LedgerError(Exception):
    """用户输入有误时抛出。由命令行入口统一打印并返回退出码 2。"""

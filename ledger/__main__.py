"""支持 python -m ledger 运行。"""

import sys

from ledger.cli import main

if __name__ == "__main__":
    sys.exit(main())

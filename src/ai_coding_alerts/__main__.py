"""Allow running as `python -m ai_coding_alerts`."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())

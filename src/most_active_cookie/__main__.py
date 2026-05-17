"""Enable ``python -m most_active_cookie``."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())

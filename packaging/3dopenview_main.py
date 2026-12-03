"""PyInstaller entry point (a script, not a module, so the package imports normally)."""

import sys

from threedopenview.app import main

if __name__ == "__main__":
    sys.exit(main())

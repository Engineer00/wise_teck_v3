"""Entry point for the Vercel demo copy (see VERCEL.md). The live site on the VPS does not use this file."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.wsgi import application  # noqa: E402

app = application

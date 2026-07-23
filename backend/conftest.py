"""Ensure the backend/ dir is importable so tests can `import common`, `datagen`, etc. without an
editable install (keeps the test run free of the heavy optional deps)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

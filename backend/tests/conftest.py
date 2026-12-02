import os
import sys
import tempfile
from pathlib import Path

# Isolated DB for every test session; never touches data/ravan.db.
os.environ["RAVAN_DATA_DIR"] = tempfile.mkdtemp(prefix="ravan-test-")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

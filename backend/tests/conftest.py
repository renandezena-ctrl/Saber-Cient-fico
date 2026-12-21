import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./test.db")
FIX = Path(__file__).parent / "fixtures"


@pytest.fixture
def fx():
    def load(name: str):
        p = FIX / name
        return json.loads(p.read_text()) if name.endswith(".json") else p.read_text()
    return load

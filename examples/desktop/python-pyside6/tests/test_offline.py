"""Example policy: preserve the local edit if its base revision is stale."""
import json
import sqlite3

import pytest

from app.modules.inventory.infrastructure.local import (
    Conflict, apply_edit, backup, migrate, replace_file,
)


def test_atomic_file_and_backup(tmp_path):
    path = tmp_path / "stock.json"
    replace_file(path, {"available": 12})
    replace_file(path, {"available": 9})
    assert json.loads(path.read_text()) == {"available": 9}
    assert json.loads((tmp_path / "stock.json.bak").read_text()) == {"available": 12}
    with pytest.raises(TypeError):
        replace_file(path, {"available": object()})
    assert json.loads(path.read_text()) == {"available": 9}


def test_upgrade_and_restore(tmp_path):
    with sqlite3.connect(":memory:") as live:
        live.executescript("""
            CREATE TABLE inventory (sku TEXT PRIMARY KEY, quantity INTEGER);
            INSERT INTO inventory VALUES ('A', 12);
            PRAGMA user_version = 1;
        """)
        backup(live, tmp_path / "before.sqlite")
        migrate(live)
        migrate(live)
        assert live.execute("SELECT * FROM inventory").fetchone() == ("A", 12, 0)
        with sqlite3.connect(tmp_path / "before.sqlite") as restored:
            assert restored.execute("PRAGMA user_version").fetchone() == (1,)
            assert restored.execute("SELECT * FROM inventory").fetchone() == ("A", 12)


def test_concurrent_edits_and_retries():
    with sqlite3.connect(":memory:") as db:
        migrate(db)
        with db:
            db.execute("INSERT INTO inventory VALUES ('A', 12, 7)")
        assert apply_edit(db, "first", "A", 7, 9)
        assert not apply_edit(db, "first", "A", 7, 9)
        with pytest.raises(Conflict):
            apply_edit(db, "second", "A", 7, 8)
        assert db.execute("SELECT * FROM inventory").fetchone() == ("A", 9, 8)
        # The user reviews both values before retrying on the latest revision.
        assert apply_edit(db, "second", "A", 8, 8)
        assert db.execute("SELECT * FROM inventory").fetchone() == ("A", 8, 9)

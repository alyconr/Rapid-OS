"""Offline storage exercises. Call from a worker with its own SQLite connection."""
import json
import os
from pathlib import Path
import sqlite3
from tempfile import NamedTemporaryFile


class Conflict(Exception):
    """A user must reconcile this edit with a more recent revision."""


def _write(path: Path, data: bytes):
    handle = NamedTemporaryFile(dir=path.parent, delete=False)
    temporary = Path(handle.name)
    try:
        with handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def replace_file(path: Path, data: dict):
    """For a single writer. Keep one recovery copy alongside the current version."""
    encoded = json.dumps(data, allow_nan=False).encode("utf8")
    if path.exists():
        previous = path.read_bytes()
        json.loads(previous)
        _write(path.with_name(path.name + ".bak"), previous)
    _write(path, encoded)


def backup(db: sqlite3.Connection, path: Path):
    if db.in_transaction:
        raise RuntimeError("Finish the current transaction before taking a backup")
    copy = sqlite3.connect(path)
    try:
        db.backup(copy)
    finally:
        copy.close()


def migrate(db: sqlite3.Connection):
    with db:
        db.execute("BEGIN IMMEDIATE")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version > 2:
            raise ValueError("Database belongs to a newer application")
        if version == 0:
            db.execute("CREATE TABLE inventory (sku TEXT PRIMARY KEY, quantity INTEGER)")
        if version < 2:
            db.execute("ALTER TABLE inventory ADD COLUMN revision INTEGER NOT NULL DEFAULT 0")
            db.execute("CREATE TABLE applied (operation TEXT PRIMARY KEY, sku TEXT, base INTEGER, quantity INTEGER)")
            db.execute("PRAGMA user_version = 2")


def apply_edit(db: sqlite3.Connection, operation: str, sku: str, base: int, quantity: int) -> bool:
    """Illustrative receiver. The caller keeps unresolved edits in its own queue."""
    if quantity < 0:
        raise ValueError("Negative inventory")
    with db:
        db.execute("BEGIN IMMEDIATE")
        prior = db.execute("SELECT sku, base, quantity FROM applied WHERE operation = ?", (operation,)).fetchone()
        if prior is not None:
            if prior != (sku, base, quantity):
                raise Conflict("Operation identifier reused with different data")
            return False
        updated = db.execute(
            "UPDATE inventory SET quantity = ?, revision = revision + 1 WHERE sku = ? AND revision = ?",
            (quantity, sku, base),
        )
        if not updated.rowcount:
            raise Conflict("Review the current revision before retrying")
        db.execute("INSERT INTO applied VALUES (?, ?, ?, ?)", (operation, sku, base, quantity))
        return True

"""Single-host atomic state/command receipts. Trusted Python transitions only."""

import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from .common import canonical, digest, integer, text


class Store:
    def __init__(self, root, component, initial):
        self.root = Path(root)
        self.root.mkdir(parents=True, mode=0o700, exist_ok=True)
        if self.root.is_symlink() or self.root.stat().st_mode & 0o077:
            raise ValueError("Private state root required")
        self.path = self.root / "state.db"
        if self.path.is_symlink():
            raise ValueError("Symlink state rejected")
        if not self.path.exists():
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
            os.close(fd)
        self.private()
        with closing(sqlite3.connect(self.path)) as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, component):
                raise ValueError("Incompatible state component")
            db.execute(
                "CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY CHECK(id=1),revision INTEGER,body TEXT,sha TEXT)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS commands(id TEXT PRIMARY KEY,digest TEXT,response TEXT)"
            )
            body = canonical(initial)
            db.execute("INSERT OR IGNORE INTO state VALUES(1,0,?,?)", (body, digest(body.encode())))
            db.execute(f"PRAGMA user_version={int(component)}")
            db.commit()

    def private(self):
        if self.path.is_symlink() or self.path.stat().st_mode & 0o077:
            raise ValueError("State permissions changed")

    def load(self, db):
        revision, body, sha = db.execute(
            "SELECT revision,body,sha FROM state WHERE id=1"
        ).fetchone()
        if digest(body.encode()) != sha:
            raise ValueError("State checksum failed")
        return revision, json.loads(body)

    def snapshot(self):
        self.private()
        with closing(sqlite3.connect(self.path)) as db:
            revision, state = self.load(db)
        return {"revision": revision, "state": state}

    def apply(self, command, transition):
        identity = text(command["id"])
        body = canonical(command)
        if len(body.encode()) > 65536:
            raise ValueError("Command exceeds 64 KiB")
        hashed = digest(body.encode())
        self.private()
        with closing(sqlite3.connect(self.path, timeout=5)) as db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute(
                "SELECT digest,response FROM commands WHERE id=?", (identity,)
            ).fetchone()
            if previous:
                if previous[0] != hashed:
                    raise ValueError("Immutable command conflict")
                return {**json.loads(previous[1]), "duplicate": True}
            revision, state = self.load(db)
            if (
                command.get("expected_revision") is not None
                and integer(command["expected_revision"], 0, 10**9) != revision
            ):
                raise ValueError("Stale expected revision")
            if db.execute("SELECT COUNT(*) FROM commands").fetchone()[0] >= 100000:
                raise ValueError("Retained command capacity reached")
            result = transition(state, command)
            stored = canonical(state)
            response = {"revision": revision + 1, "result": result, "duplicate": False}
            encoded = canonical(response)
            if len(stored.encode()) > 1024 * 1024 or len(encoded.encode()) > 128 * 1024:
                raise ValueError("State/receipt size bound")
            db.execute(
                "UPDATE state SET revision=?,body=?,sha=? WHERE id=1",
                (revision + 1, stored, digest(stored.encode())),
            )
            db.execute("INSERT INTO commands VALUES(?,?,?)", (identity, hashed, encoded))
            db.commit()
        return response

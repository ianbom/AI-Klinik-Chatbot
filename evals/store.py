"""Jurnal SQLite, batas penggunaan, dan jalur artefak evaluasi."""

import hashlib
import json
import os
import sqlite3
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT.parent / "backend"
LOCAL = ROOT / ".local"
LIMIT = 1_000_000_000  # Nanodolar AS.
INPUT_RATE, OUTPUT_RATE = 300, 1200  # DeepSeek Flash, tarif puncak per token.


def encode(value):
    return json.dumps(value, ensure_ascii=False, default=str)


@contextmanager
def database():
    LOCAL.mkdir(exist_ok=True)
    with closing(sqlite3.connect(LOCAL / "journal.sqlite", timeout=30)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript("""
            CREATE TABLE IF NOT EXISTS run (id TEXT PRIMARY KEY, version TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS session (
                id TEXT PRIMARY KEY, persona TEXT NOT NULL, scenario TEXT NOT NULL,
                config TEXT NOT NULL, initial TEXT, evaluation TEXT,
                UNIQUE (persona, scenario, id)
            );
            CREATE TABLE IF NOT EXISTS turn (
                session TEXT NOT NULL REFERENCES session(id), n INTEGER NOT NULL,
                marker TEXT NOT NULL UNIQUE, message TEXT NOT NULL, before TEXT,
                result TEXT, PRIMARY KEY (session, n)
            );
            CREATE TABLE IF NOT EXISTS usage (
                id TEXT PRIMARY KEY, marker TEXT NOT NULL REFERENCES turn(marker),
                cost INTEGER NOT NULL, status INTEGER, tokens_in INTEGER, tokens_out INTEGER
            );
        """)
        yield db


def fingerprint():
    digest = hashlib.sha256()
    for path in sorted(
        [
            *BACKEND.glob("app/**/*.py"),
            *BACKEND.glob("alembic/**/*.py"),
            BACKEND / "uv.lock",
        ]
    ):
        digest.update(path.relative_to(BACKEND).as_posix().encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def run_id(db, start=False):
    row = db.execute("SELECT * FROM run").fetchone()
    if not row and start:
        version = fingerprint()
        stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        db.execute(
            "INSERT INTO run VALUES (?, ?)", (f"RUN_{stamp}_{uuid4().hex[:8]}", version)
        )
        row = db.execute("SELECT * FROM run").fetchone()
    if not row:
        raise ValueError("Belum ada run. Mulai dengan chat.py start.")
    if start and row["version"] != fingerprint():
        raise ValueError("Versi aplikasi berubah selama run.")
    return row["id"]


def reserve(marker, input_bound, output_bound):
    with database() as db, db:
        db.execute("BEGIN IMMEDIATE")
        spent = db.execute("SELECT COALESCE(SUM(cost),0) FROM usage").fetchone()[0]
        amount = input_bound * INPUT_RATE + output_bound * OUTPUT_RATE
        if spent + amount > LIMIT:
            raise BudgetLimit("Plafon DeepSeek tercapai")
        key = uuid4().hex
        db.execute(
            "INSERT INTO usage (id, marker, cost) VALUES (?, ?, ?)",
            (key, marker, amount),
        )
        return key


class BudgetLimit(RuntimeError):
    pass


def settle(key, status, tokens_in=None, tokens_out=None):
    with database() as db, db:
        if tokens_in is None or tokens_out is None:
            db.execute("UPDATE usage SET status=? WHERE id=?", (status, key))
            return
        db.execute(
            "UPDATE usage SET status=?, tokens_in=?, tokens_out=?, cost=? WHERE id=?",
            (
                status,
                tokens_in,
                tokens_out,
                tokens_in * INPUT_RATE + tokens_out * OUTPUT_RATE,
                key,
            ),
        )


def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    temporary.write_text(content, encoding="utf-8")
    os.replace(temporary, path)


def write_json(path, value):
    atomic(path, json.dumps(value, ensure_ascii=False, default=str, indent=2) + "\n")

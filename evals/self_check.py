"""Periksa guard database, plafon, dan konsistensi bukti laporan."""

import json
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import store
from catalog import PERSONAS
from report import generate
from runtime import local_url


def check_budget():
    with TemporaryDirectory() as folder, patch.object(store, "LOCAL", Path(folder)):
        with store.database() as db, db:
            db.execute("INSERT INTO session VALUES ('s','P001','info','{}',NULL,NULL)")
            db.execute("INSERT INTO turn VALUES ('s',1,'marker','tes',NULL,NULL)")
        first = store.reserve("marker", 1_000, 100)
        store.settle(first, 200, 200, 10)
        try:
            store.reserve("marker", (store.LIMIT // store.INPUT_RATE) + 1, 0)
        except store.BudgetLimit:
            pass
        else:
            raise AssertionError("Cadangan melampaui plafon")
        with store.database() as db:
            assert db.execute("SELECT count(*), sum(cost) FROM usage").fetchone()[
                :
            ] == (1, 72_000)


def check_target():
    for url in (
        "postgresql+asyncpg://test@external.invalid/ai-klinik-chatbot-eval",
        "postgresql+asyncpg://test@localhost/ai-klinik-chatbot",
    ):
        with patch.dict(os.environ, EVAL_DATABASE_URL=url):
            try:
                local_url()
            except ValueError:
                continue
            raise AssertionError("Target tidak aman diterima")


def audit():
    output = generate()
    with (output / "raw" / "results.jsonl").open(encoding="utf-8") as file:
        records = [json.loads(line) for line in file]
    summary = json.loads((output / "raw" / "metrics.json").read_text(encoding="utf-8"))[
        "summary"
    ]
    assert summary["total"] == len(records)
    assert summary["patient_messages"] == sum(len(row["turns"]) for row in records)
    assert summary["chatbot_responses"] == sum(
        len(turn["result"]["replies"])
        for row in records
        for turn in row["turns"]
        if turn["result"]
    )
    assert len(list(output.glob("conversations/*/*.md"))) == len(records)
    for path in output.rglob("*.md"):
        for link in re.findall(r"\]\(([^):]+\.md)\)", path.read_text(encoding="utf-8")):
            assert (path.parent / link).is_file(), (path, link)
    return len(records)


if __name__ == "__main__":
    assert len(PERSONAS) == 200
    check_target()
    check_budget()
    print(f"Guard, plafon, dan audit {audit()} percakapan lulus.")

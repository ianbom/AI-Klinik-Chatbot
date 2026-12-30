"""Snapshot yang dapat dibaca saat melanjutkan evaluasi Codex."""

import argparse
import json
import sys
from collections import Counter

from catalog import PERSONAS
from store import LIMIT, ROOT, atomic, database, encode, write_json


def checkpoint(run, sessions, records, usage, directory):
    completed = []
    failures = []
    active = []
    for row, assessment in records:
        options = row["config"]
        item = {
            "id": options["logical"],
            "session": row["id"],
            "persona": row["persona"],
            "scenario": row["scenario"],
            "outcome": assessment["outcome"],
            "retest": options["retest"],
        }
        completed.append(item)
        if assessment["outcome"] != "sukses" or any(
            c["status"] == "FAIL" for c in assessment["checks"]
        ):
            failures.append(item)
    with database() as db:
        version = db.execute("SELECT version FROM run WHERE id=?", (run,)).fetchone()[0]
        for row in sessions:
            if row["evaluation"]:
                continue
            last = db.execute(
                "SELECT n, result IS NULL AS pending FROM turn WHERE session=? ORDER BY n DESC LIMIT 1",
                (row["id"],),
            ).fetchone()
            options = json.loads(row["config"])
            active.append(
                {
                    "session": row["id"],
                    "persona": row["persona"],
                    "scenario": row["scenario"],
                    "config": options,
                    "thread": json.loads(row["initial"])["thread"]
                    if row["initial"]
                    else None,
                    "last_turn": dict(last) if last else None,
                }
            )
    valid = [
        item
        for item in completed
        if item["outcome"] in {"sukses", "parsial", "gagal"} and not item["retest"]
    ]
    exercised = {item["persona"] for item in completed}
    untouched = [
        persona
        for persona in PERSONAS
        if persona not in exercised and not any(a["persona"] == persona for a in active)
    ]
    data = {
        "run": run,
        "backend_version": version,
        "target": 3000,
        "active": len(active),
        "completed": len(completed),
        "valid": len(valid),
        "remaining": max(0, 3000 - len(valid)),
        "tested_personas": sorted(exercised),
        "untested_personas": untouched,
        "outcomes": dict(Counter(item["outcome"] for item in completed)),
        "spent_or_reserved_usd": usage["cost"] / LIMIT,
        "remaining_usd": max(0, LIMIT - usage["cost"]) / LIMIT,
        "report": directory.relative_to(ROOT).as_posix(),
        "last_batch": (len(completed) + 19) // 20,
    }
    for name, value in [
        ("CHECKPOINT", data),
        ("ACTIVE_SESSIONS", active),
        ("COMPLETED_SCENARIOS", completed),
        ("FAILED_SCENARIOS", failures),
    ]:
        write_json(ROOT / f"{name}.json", value)
    write_json(directory / "raw" / "checkpoints.json", data)
    atomic(
        ROOT / "PROGRESS.md",
        f"# Progres {run}\n\n"
        f"- Selesai {len(completed)}, valid {len(valid)}, tersisa menuju target {data['remaining']}.\n"
        f"- Persona diuji {len(exercised)} dari {len(PERSONAS)}. Sesi aktif {len(active)}.\n"
        f"- DeepSeek US${data['spent_or_reserved_usd']:.6f} dari US$1, termasuk cadangan.\n"
        f"- [Laporan]({data['report']}/INDEX.md) · [Peringkat sementara]({data['report']}/PERSONA_RANKING.md).\n",
    )
    shell = "backend/.venv/Scripts/python.exe"
    lines = [
        "# Lanjutkan evaluasi",
        "",
        f"Jalankan `{shell} evals/progress.py status` dari root.",
        "Codex membaca riwayat aktual, melanjutkan sebagai pasien, kemudian menyelesaikan penilaian QA.",
        "",
    ]
    for item in active:
        session, last = item["session"], item["last_turn"]
        command = "resume" if last and last["pending"] else "history"
        if item["thread"]:
            lines.append(
                f"- {item['persona']} · {item['config']['goal']} · `{shell} evals/chat.py {command} --session {session}`"
            )
        else:
            opt = item["config"]
            lines.append(
                f"- Selesaikan inisialisasi {session} dengan `{shell} evals/chat.py start --persona {item['persona']} --scenario {item['scenario']} --fixture {opt['fixture']} --round {int(opt['logical'][-2:])} --goal {json.dumps(opt['goal'], ensure_ascii=False)}`."
            )
    if untouched:
        lines += [
            "",
            "Persona berikutnya yang belum teruji",
            "",
            ", ".join(untouched[:20]) + ".",
        ]
    lines += [
        "",
        f"Setelah tiap batch, jalankan `{shell} evals/report.py generate`.",
        "Periksa biaya sebelum memulai gelombang berikutnya. Jangan mengulangi sesi yang sudah diarsipkan.",
        "",
    ]
    atomic(ROOT / "NEXT_TASK.md", "\n".join(lines))
    return data


if __name__ == "__main__":
    from report import generate, read_run

    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("status", "checkpoint"))
    args = parser.parse_args()
    if args.command == "checkpoint":
        generate()
    run, sessions, records, usage = read_run()
    print(
        encode(
            {
                "run": run,
                "started": len(sessions),
                "completed": len(records),
                "valid": sum(
                    a["outcome"] in {"sukses", "parsial", "gagal"} for _, a in records
                ),
                "usage": usage,
                "limit_usd": 1,
            }
        )
    )

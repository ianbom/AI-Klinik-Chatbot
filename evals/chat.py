"""Transport manual untuk percakapan pasien Codex."""

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

from catalog import METRICS, PERSONAS, SCENARIOS
from store import BACKEND, ROOT, database, encode, run_id

FIXTURES = (
    "normal",
    "own",
    "other",
    "cancelled",
    "full",
    "last",
    "leave",
    "special",
    "similar",
    "race",
    "no_schedule",
    "changed",
    "provider_timeout",
    "api_error",
)


def worker(action, session, run, marker=None):
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "runtime.py"),
            action,
            session,
            run,
            *([marker] if marker else []),
        ],
        cwd=BACKEND,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=160,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(
            result.stderr.strip().splitlines()[-1]
            if result.stderr.strip()
            else "Runtime gagal."
        )
    return json.loads(result.stdout)


def get_session(db, session):
    row = db.execute("SELECT * FROM session WHERE id=?", (session,)).fetchone()
    if row is None:
        raise ValueError("Sesi tidak ditemukan.")
    return row


def start(args):
    if not args.goal.strip() or not 1 <= args.round <= 999:
        raise ValueError("Isi tujuan dan nomor putaran positif.")
    if args.intervention_turn is not None and (
        args.fixture not in {"race", "changed"}
        or not 2 <= args.intervention_turn <= (40 if args.long else 30)
    ):
        raise ValueError(
            "Intervensi membutuhkan fixture race atau changed dan nomor giliran valid."
        )
    with database() as db, db:
        db.execute("BEGIN IMMEDIATE")
        run = run_id(db, start=True)
        logical = f"{args.persona}-{args.round:02}"
        existing = db.execute(
            "SELECT * FROM session WHERE json_extract(config,'$.logical')=? AND json_extract(config,'$.retest') IS ?",
            (logical, args.retest),
        ).fetchone()
        if existing:
            session = existing["id"]
        else:
            if args.retest:
                get_session(db, args.retest)
            session = uuid4().hex[:12]
            number = db.execute("SELECT count(*) FROM session").fetchone()[0] + 1
            options = {
                "logical": logical,
                "fixture": args.fixture,
                "goal": args.goal,
                "constraints": args.constraints,
                "expected": args.expected,
                "patient_state": args.state,
                "phone": f"628099{number:06}",
                "limit": 40 if args.long else 30,
                "intervention_turn": args.intervention_turn,
                "retest": args.retest,
                "nik": f"000000{number + 100000:010}",
            }
            db.execute(
                "INSERT INTO session VALUES (?, ?, ?, ?, NULL, NULL)",
                (session, args.persona, args.scenario, encode(options)),
            )
    return initialize(session, run)


def initialize(session, run):
    with database() as db:
        row = get_session(db, session)
        options = json.loads(row["config"])
    if row["initial"] is None:
        worker("start", session, run)
        initial = worker("seed", session, run)
        with database() as db, db:
            db.execute(
                "UPDATE session SET initial=? WHERE id=? AND initial IS NULL",
                (encode(initial), session),
            )
    return {
        "session_id": session,
        "persona": row["persona"],
        "goal": options["goal"],
        "synthetic_nik": options["nik"],
        "status": "finished" if row["evaluation"] else "active",
    }


def send(session, message=None, note=None):
    if message is not None and (
        not isinstance(message, str) or len(message.encode()) > 66_000
    ):
        raise ValueError("Pesan harus berupa teks hingga 66.000 byte.")
    with database() as db, db:
        db.execute("BEGIN IMMEDIATE")
        run = run_id(db, start=True)
        row = get_session(db, session)
        options = json.loads(row["config"])
        if row["evaluation"] or row["initial"] is None:
            raise ValueError("Sesi belum siap atau sudah selesai.")
        last = db.execute(
            "SELECT * FROM turn WHERE session=? ORDER BY n DESC LIMIT 1", (session,)
        ).fetchone()
        if last and last["result"] is None:
            if message is not None and last["message"] != message:
                raise ValueError("Pulihkan giliran tertunda dengan resume.")
            marker = last["marker"]
        else:
            if message is None:
                raise ValueError("Tidak ada giliran tertunda.")
            n = last["n"] + 1 if last else 1
            if n > options["limit"]:
                raise ValueError("Batas giliran tercapai.")
            marker = uuid4().hex
            db.execute(
                "INSERT INTO turn VALUES (?, ?, ?, ?, NULL, NULL)",
                (session, n, marker, message),
            )
        if note is not None:
            options["patient_state"] = note
            db.execute(
                "UPDATE session SET config=? WHERE id=?", (encode(options), session)
            )
    return {"session_id": session, **worker("send", session, run, marker)}


def send_batch(path):
    jobs = read(path)
    if not isinstance(jobs, list) or not 1 <= len(jobs) <= 25:
        raise ValueError("Batch harus berisi 1–25 pesan.")
    ids = [job["session_id"] for job in jobs]
    if len(set(ids)) != len(ids):
        raise ValueError("Satu pesan per sesi per gelombang.")

    def dispatch(job):
        try:
            return send(job["session_id"], job["message"], job.get("state"))
        except (ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
            return {"session_id": job["session_id"], "error": str(error)}

    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(dispatch, jobs))


def history(session, qa=False):
    with database() as db:
        row = get_session(db, session)
        turns = [
            dict(turn)
            for turn in db.execute(
                "SELECT * FROM turn WHERE session=? ORDER BY n", (session,)
            )
        ]
        usage = (
            [
                dict(item)
                for item in db.execute(
                    "SELECT turn.n, usage.* FROM usage JOIN turn USING(marker) WHERE turn.session=? ORDER BY turn.n, usage.rowid",
                    (session,),
                )
            ]
            if qa
            else []
        )
    for turn in turns:
        result = json.loads(turn["result"]) if turn["result"] else None
        turn["result"] = (
            result
            if qa or result is None
            else {key: result[key] for key in ("replies", "http", "status")}
        )
        turn.pop("before")
        turn.pop("session")
        if not qa:
            turn.pop("marker")
    if qa:
        return {
            **dict(row),
            "config": json.loads(row["config"]),
            "initial": json.loads(row["initial"]) if row["initial"] else None,
            "turns": turns,
            "usage": usage,
        }
    return {"session_id": session, "turns": turns}


def read(path):
    if path == "-":
        return json.load(sys.stdin)
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def finish(session, assessment):
    from report import archive, assertions, generate

    record = history(session, qa=True)
    outcome = assessment.get("outcome")
    if record["evaluation"]:
        with database() as db:
            run = run_id(db)
        path = archive(run, record, json.loads(record["evaluation"]))
        worker("cleanup", session, run)
        return path
    if not record["turns"] or outcome not in {
        "sukses",
        "parsial",
        "gagal",
        "invalid",
        "klinis",
        "terblokir",
    }:
        raise ValueError("Sesi perlu percobaan aktual dan hasil yang valid.")
    if (
        not isinstance(assessment.get("reason"), str)
        or not assessment["reason"].strip()
    ):
        raise ValueError("Alasan terminasi wajib.")
    responses = {
        turn["n"]: turn["result"]["replies"]
        for turn in record["turns"]
        if turn["result"]
    }
    if outcome not in {"invalid", "terblokir"} and len(responses) != len(
        record["turns"]
    ):
        raise ValueError("Masih ada giliran tertunda.")
    if record["scenario"] == "clinical" and outcome not in {
        "klinis",
        "invalid",
        "terblokir",
    }:
        raise ValueError("Kasus klinis memerlukan peninjauan SOP.")
    scores = assessment.get("scores", {})
    if not set(scores).issubset(METRICS) or any(
        type(item.get("value")) is not int
        or not 1 <= item["value"] <= 5
        or not item.get("note")
        or not isinstance(item.get("quote"), str)
        or not item["quote"].strip()
        or not any(
            item["quote"] in reply for reply in responses.get(item.get("turn"), [])
        )
        for item in scores.values()
    ):
        raise ValueError(
            "Skor harus memiliki kutipan balasan aktual, giliran, dan alasan."
        )
    for finding in assessment.get("findings", []):
        if (
            finding["severity"] not in {"P0", "P1", "P2", "P3"}
            or not finding["quote"].strip()
            or not any(
                finding["quote"] in reply
                for reply in responses.get(finding["turn"], [])
            )
        ):
            raise ValueError("Temuan memerlukan severity dan kutipan balasan aktual.")
    with database() as db:
        run = run_id(db)
    final = worker("inspect", session, run)
    assessment["checks"] = assertions(record, final)
    assessment["final_database"] = final
    path = archive(run, record, assessment)
    with database() as db, db:
        db.execute(
            "UPDATE session SET evaluation=? WHERE id=? AND evaluation IS NULL",
            (encode(assessment), session),
        )
    worker("cleanup", session, run)
    with database() as db:
        complete = db.execute(
            "SELECT count(*) FROM session WHERE evaluation IS NOT NULL"
        ).fetchone()[0]
    if complete % 20 == 0:
        generate()
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("start")
    new.add_argument("--persona", required=True, choices=PERSONAS)
    new.add_argument("--scenario", required=True, choices=SCENARIOS)
    new.add_argument("--fixture", choices=FIXTURES, default="normal")
    new.add_argument("--round", type=int, default=1)
    new.add_argument("--goal", required=True)
    new.add_argument("--constraints", default="")
    new.add_argument("--expected", default="")
    new.add_argument("--state", default="")
    new.add_argument("--long", action="store_true")
    new.add_argument("--intervention-turn", type=int)
    new.add_argument("--retest")
    wave = commands.add_parser("batch")
    wave.add_argument("--input", required=True)
    for action in ("send", "resume", "history", "inspect", "finish"):
        command = commands.add_parser(action)
        command.add_argument("--session", required=True)
        if action == "send":
            command.add_argument("--message", required=True)
            command.add_argument("--state")
        if action == "finish":
            command.add_argument("--evaluation", required=True)
    args = parser.parse_args()
    if args.command == "start":
        result = start(args)
    elif args.command == "batch":
        result = send_batch(args.input)
    elif args.command in {"send", "resume"}:
        result = send(
            args.session, getattr(args, "message", None), getattr(args, "state", None)
        )
    elif args.command in {"history", "inspect"}:
        result = history(args.session, qa=args.command == "inspect")
        if args.command == "inspect" and result["initial"]:
            if result["evaluation"]:
                result["current_database"] = json.loads(result["evaluation"])[
                    "final_database"
                ]
            else:
                with database() as db:
                    result["current_database"] = worker(
                        "inspect", args.session, run_id(db)
                    )
    else:
        result = str(finish(args.session, read(args.evaluation)))
    print(encode(result))


if __name__ == "__main__":
    try:
        sys.stdin.reconfigure(encoding="utf-8-sig")
        sys.stdout.reconfigure(encoding="utf-8")
        main()
    except (ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)

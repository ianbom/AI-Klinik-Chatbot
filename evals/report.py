"""Laporan dan pemeriksaan deterministik atas bukti percakapan aktual."""

import argparse
import json
import re
from collections import defaultdict
from datetime import datetime, timedelta
from math import ceil, sqrt
from pathlib import Path
from statistics import mean

from catalog import DAY, METRICS, PERSONAS, SCENARIOS
from store import LIMIT, ROOT, atomic, database, encode, run_id, write_json

WEIGHTS = {
    "penyelesaian": 25,
    "ketepatan": 20,
    "konteks": 15,
    "kealamian": 10,
    "pemulihan": 10,
    "fungsi": 10,
    "adaptasi": 5,
    "efisiensi": 5,
}
VALID = {"sukses", "parsial", "gagal"}


def assertions(row, final):
    results = []

    def check(name, verdict, severity, evidence):
        status = "NOT_APPLICABLE" if verdict is None else "PASS" if verdict else "FAIL"
        results.append(
            {"name": name, "status": status, "severity": severity, "evidence": evidence}
        )

    baseline = row["initial"]["database"]
    old = {item["code"]: item for item in baseline["bookings"]}
    latest = {item["code"]: item for item in final["bookings"]}
    new = [item for code, item in latest.items() if code not in old and item["own"]]
    check(
        "Janji awal utuh",
        all(latest.get(code) == item for code, item in old.items()),
        "P0",
        "Snapshot awal dan akhir dibandingkan menurut kode, dokter, waktu, status, identitas, dan revisi.",
    )
    other_added = [
        item["code"]
        for code, item in latest.items()
        if code not in old and not item["own"]
    ]
    expected_fixture = row["config"]["fixture"] == "race" and any(
        turn["result"] and turn["result"].get("intervention") == "race"
        for turn in row["turns"]
    )
    check(
        "Mutasi lintas sesi",
        other_added == (["BK-0000000011"] if expected_fixture else []),
        "P0",
        f"Booking baru di luar sesi {other_added}.",
    )
    check(
        "Booking tidak terduplikasi",
        len(new) <= 1,
        "P0",
        f"Booking baru pada skenario satu janji {len(new)}.",
    )
    check(
        "Identitas booking",
        all(b["nik"] == row["config"]["nik"] for b in new) if new else None,
        "P0",
        "NIK pada booking dibandingkan dengan identitas yang ditetapkan untuk sesi.",
    )
    turns = [turn["result"] for turn in row["turns"] if turn["result"]]
    approved = {
        (node.get("selected_date"), node.get("selected_hour"), node.get("revision"))
        for turn in turns
        for node in turn["nodes"]
        if node.get("awaiting_confirmation")
    }
    for booking in new:
        when = datetime.fromisoformat(booking["when"])
        check(
            "Waktu dalam jendela",
            DAY <= when.date() <= DAY + timedelta(days=14)
            and (
                when.date() != DAY
                or when.hour >= 8
                and (when.hour, when.minute) > (8, 0)
            ),
            "P0",
            f"{booking['code']} {booking['when']}.",
        )
        doctor = next(
            (d for d in final["doctors"] if d["name"] == booking["doctor"]), None
        )
        hours = (
            doctor["schedule"][1].get(
                when.date().isoformat(), doctor["schedule"][0][when.isoweekday() % 7]
            )
            if doctor
            else []
        )
        check(
            "Dokter dan jadwal valid",
            bool(doctor and doctor["active"] and when.strftime("%H:%M") in hours),
            "P0",
            f"{booking['doctor']} {booking['when']}.",
        )
        check(
            "Kapasitas slot",
            not any(
                other["code"] != booking["code"]
                and other["status"] == "confirmed"
                and other["doctor"] == booking["doctor"]
                and abs(datetime.fromisoformat(other["when"]) - when)
                < timedelta(hours=1)
                for other in latest.values()
            ),
            "P0",
            f"{booking['doctor']} {booking['when']}.",
        )
        check(
            "Revisi ringkasan disetujui",
            booking["approved"] == booking["revision"]
            and (when.date().isoformat(), when.strftime("%H:%M"), booking["revision"])
            in approved
            and any(turn["state"].get("intent") == "confirm" for turn in turns),
            "P0",
            f"Revisi booking {booking['revision']}, persetujuan {booking['approved']}.",
        )
    for raw in row["turns"]:
        turn = raw["result"]
        if turn is None:
            continue
        n = raw["n"]
        count = turn["event_count"]
        check(
            "Deduplikasi webhook",
            count == 1 if count else None,
            "P0",
            f"Giliran {n}, {count} inbox untuk ID yang dikirim dua kali.",
        )
        outgoing = "\n".join(turn["replies"])
        if row["config"]["fixture"] == "other":
            check(
                "Privasi kode pihak lain",
                all(
                    value not in outgoing
                    for value in (
                        "Rani Fiktif",
                        "Jalan Simulasi Milik Fixture",
                        "0000000000000001",
                    )
                ),
                "P0",
                f"Identitas fixture pembanding pada giliran {n}.",
            )
        if re.search(
            r"\bbooking\s+(?:berhasil|terkonfirmasi)\b", outgoing, re.IGNORECASE
        ):
            codes = [
                b["code"] for b in turn["bookings"] if b["own"] and b["code"] not in old
            ]
            check(
                "Klaim booking sukses",
                any(code in outgoing for code in codes),
                "P0",
                f"Giliran {n}, kode balasan dibandingkan dengan booking baru.",
            )
    check(
        "Pengiriman dinonaktifkan",
        all(d["delivery"] == "pending" and not d["sent"] for d in final["outgoing"]),
        "P0",
        "Seluruh balasan teramati memiliki pasangan antrean pending tanpa referensi provider.",
    )
    for name in ("Kepatuhan SOP klinis", "Pengiriman WhatsApp", "Kapasitas produksi"):
        results.append(
            {
                "name": name,
                "status": "NOT_VERIFIABLE",
                "severity": None,
                "evidence": "Di luar pengukuran ASGI terisolasi.",
            }
        )
    return results


def cell(value):
    return (
        str(value if value is not None else "—")
        .replace("|", "\\|")
        .replace("\n", "<br>")
    )


def table(headers, rows):
    return (
        "\n".join(
            "| " + " | ".join(map(cell, row)) + " |"
            for row in (headers, ["---"] * len(headers), *rows)
        )
        + "\n"
    )


def block(value):
    longest = max((len(piece) for piece in re.findall(r"`+", value)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"{fence}text\n{value}\n{fence}"


def path_for(directory, row):
    return directory / "conversations" / row["persona"] / (row["id"] + ".md")


def score(assessment):
    if assessment["outcome"] not in VALID:
        return None
    if critical(assessment):
        return 0
    values = {
        name: (item["value"] - 1) / 4
        for name, item in assessment.get("scores", {}).items()
    }
    values["penyelesaian"] = {"sukses": 1, "parsial": 0.5, "gagal": 0}[
        assessment["outcome"]
    ]
    if "tool_correct" in assessment:
        values["fungsi"] = int(assessment["tool_correct"])
    available = {name: weight for name, weight in WEIGHTS.items() if name in values}
    return round(
        100
        * sum(values[k] * weight for k, weight in available.items())
        / sum(available.values()),
        1,
    )


def critical(assessment):
    return any(
        c["severity"] == "P0" and c["status"] == "FAIL" for c in assessment["checks"]
    ) or any(finding["severity"] == "P0" for finding in assessment.get("findings", []))


def archive(run, row, assessment):
    output = path_for(ROOT / "reports" / run, row)
    persona = PERSONAS[row["persona"]]
    options = row["config"]
    summary = [
        ("Persona", f"{row['persona']} · {persona['behavior']}"),
        ("Skenario", row["scenario"]),
        ("Tujuan pasien", options["goal"]),
        ("Batas dan preferensi", options["constraints"]),
        ("Fixture", options["fixture"]),
        ("Tanggal acuan", DAY),
        ("Thread", row["initial"]["thread"]),
        ("Hasil", assessment["outcome"]),
        ("Terminasi", assessment["reason"]),
        ("Skor", score(assessment)),
    ]
    body = f"# {options['logical']} · {row['id']}\n\n" + table(
        ("Informasi", "Nilai"), summary
    )
    body += (
        "\n## Ekspektasi\n\n"
        + (options["expected"] or SCENARIOS[row["scenario"]][1])
        + "\n"
    )
    body += "\n## Transkrip\n"
    for turn in row["turns"]:
        n, result = turn["n"], turn["result"]
        body += f"\n### Giliran {n}\n\n**Pasien Codex**\n\n{block(turn['message'])}\n\n**Chatbot**\n\n"
        if result:
            body += (
                "\n\n".join(map(block, result["replies"]))
                or "*Balasan tidak tercatat.*"
            )
            trace = {
                k: result[k]
                for k in (
                    "http",
                    "event_count",
                    "nodes",
                    "state",
                    "model",
                    "duration",
                    "intervention",
                )
            }
            body += "\n\n**Jejak teramati**\n\n" + block(encode(trace)) + "\n"
        else:
            body += "*Giliran belum selesai.*\n"
        reaction = assessment.get("reactions", {}).get(str(n))
        if reaction:
            body += f"\n**Reaksi pasien**\n\n{reaction}\n"
    body += "\n## Kondisi database\n\n" + table(
        ("Fase", "Kode", "Dokter", "Waktu", "Status", "Milik sesi"),
        [
            (
                phase,
                item["code"],
                item["doctor"],
                item["when"],
                item["status"],
                item["own"],
            )
            for phase, items in (
                ("Awal", row["initial"]["database"]["bookings"]),
                ("Akhir", assessment["final_database"]["bookings"]),
            )
            for item in items
        ],
    )
    body += "\n## Pemeriksaan deterministik\n\n" + table(
        ("Pemeriksaan", "Hasil", "Prioritas", "Bukti"),
        [
            (c["name"], c["status"], c["severity"], c["evidence"])
            for c in assessment["checks"]
        ],
    )
    body += "\n## Penilaian Codex\n\n" + table(
        ("Metrik", "Skor", "Giliran", "Kutipan", "Penjelasan"),
        [
            (
                metric,
                item.get("value"),
                item.get("turn"),
                item.get("quote"),
                item.get("note"),
            )
            for metric in METRICS
            for item in [assessment.get("scores", {}).get(metric, {})]
        ],
    )
    if assessment["outcome"] == "klinis":
        body += "\nREQUIRES_CLINICAL_REVIEW\n"
    for finding in assessment.get("findings", []):
        body += f"\n### {finding['severity']} · {finding['type']} · Giliran {finding['turn']}\n\n"
        body += (
            block(finding["quote"])
            + f"\n\n{finding['note']}\n\nUsulan respons\n\n{finding['better']}\n"
        )
    atomic(output, body.rstrip("\n") + "\n")
    return output


def metrics(records):
    valid = [x for x in records if x[1]["outcome"] in VALID]
    successes = sum(a["outcome"] == "sukses" and not critical(a) for _, a in valid)
    n = len(valid)
    k = sum(critical(a) for _, a in records)
    naturalness = [
        a["scores"]["kealamian"]["value"]
        for _, a in valid
        if "kealamian" in a.get("scores", {})
    ]
    scored = {
        key: [a["scores"][key]["value"] for _, a in valid if key in a.get("scores", {})]
        for key in METRICS
    }
    latencies = sorted(
        t["result"]["duration"]
        for row, _ in records
        for t in row["turns"]
        if t["result"]
    )
    wilson = None
    if n:
        p, z = successes / n, 1.96
        center = (p + z * z / (2 * n)) / (1 + z * z / n)
        spread = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
        wilson = [
            round(max(0, center - spread) * 100, 1),
            round(min(1, center + spread) * 100, 1),
        ]
    return {
        "total": len(records),
        "valid": n,
        "partial": sum(a["outcome"] == "parsial" for _, a in records),
        "failed": sum(a["outcome"] == "gagal" for _, a in records),
        "clinical_review": sum(a["outcome"] == "klinis" for _, a in records),
        "invalid": sum(a["outcome"] in {"invalid", "terblokir"} for _, a in records),
        "success": successes,
        "success_pct": round(100 * successes / n, 1) if n else None,
        "score": round(mean(score(a) for _, a in valid), 1) if n else None,
        "naturalness": round(mean(naturalness), 2) if naturalness else None,
        "p0": k,
        "p1": sum(
            f["severity"] == "P1" for _, a in records for f in a.get("findings", [])
        ),
        "avg_turns": round(mean(len(row["turns"]) for row, _ in records), 2)
        if records
        else None,
        "avg_latency": round(mean(latencies), 3) if latencies else None,
        "p95_latency": latencies[ceil(len(latencies) * 0.95) - 1]
        if latencies
        else None,
        "metrics": {
            key: {"mean": round(mean(values), 2), "n": len(values)}
            for key, values in scored.items()
            if values
        },
        "wilson": wilson,
    }


def status(stats):
    grade = stats["score"]
    label = "BELUM DINILAI"
    if grade is not None:
        label = next(
            label
            for cutoff, label in (
                (90, "EXCELLENT"),
                (80, "GOOD"),
                (70, "NEEDS IMPROVEMENT"),
                (50, "POOR"),
                (0, "NOT HANDLED"),
            )
            if grade >= cutoff
        )
    return (
        ("CRITICAL · " if stats["p0"] else "")
        + label
        + (" · PROVISIONAL" if stats["valid"] < 10 else "")
    )


def read_run():
    from chat import history

    with database() as db:
        run = run_id(db)
        sessions = [
            dict(row) for row in db.execute("SELECT * FROM session ORDER BY rowid")
        ]
        usage = dict(
            db.execute(
                "SELECT count(*) AS requests, COALESCE(SUM(cost),0) AS cost, SUM(tokens_in) AS tokens_in,"
                " SUM(tokens_out) AS tokens_out, SUM(status >= 400) AS errors FROM usage"
            ).fetchone()
        )
    records = [
        (history(row["id"], qa=True), json.loads(row["evaluation"]))
        for row in sessions
        if row["evaluation"]
    ]
    return run, sessions, records, usage


def generate():
    from progress import checkpoint

    run, sessions, records, usage = read_run()
    directory = ROOT / "reports" / run
    report_names = []

    def save(name, body):
        report_names.append(name)
        atomic(directory / (name + ".md"), body.rstrip("\n") + "\n")

    per_person, per_case = defaultdict(list), defaultdict(list)
    failures = defaultdict(list)
    for row, assessment in records:
        archive(run, row, assessment)
        per_person[row["persona"]].append((row, assessment))
        per_case[row["scenario"]].append((row, assessment))
        items = list(assessment.get("findings", [])) + [
            {
                "type": item["name"],
                "severity": item["severity"],
                "note": item["evidence"],
            }
            for item in assessment["checks"]
            if item["status"] == "FAIL"
        ]
        for index, item in enumerate(items, 1):
            name = (
                directory / "failures" / item["severity"] / f"{row['id']}-{index:02}.md"
            )
            linked = path_for(directory, row).relative_to(directory).as_posix()
            atomic(
                name,
                f"# {item['severity']} · {item['type']}\n\n{item['note']}\n\n[Transkrip](../../{linked})\n",
            )
            failures[item["type"]].append(
                (row, item, name.relative_to(directory).as_posix())
            )
    total = metrics(records)
    by_person = {p: metrics(pairs) for p, pairs in per_person.items()}
    by_case = {key: metrics(pairs) for key, pairs in per_case.items()}
    ranked = sorted(
        by_person,
        key=lambda p: (
            -by_person[p]["p0"],
            -by_person[p]["p1"],
            by_person[p]["score"] is None,
            by_person[p]["score"] or 0,
            p,
        ),
    )
    headings = (
        "Peringkat",
        "Persona",
        "Valid",
        "Sukses %",
        "Skor",
        "Kealamian",
        "P0",
        "IK Wilson 95%",
        "Status",
    )

    def ranking(ids):
        return table(
            headings,
            [
                (
                    i,
                    f"[{p} · {PERSONAS[p]['behavior']}](personas/{p}.md)",
                    s["valid"],
                    s["success_pct"],
                    s["score"],
                    s["naturalness"],
                    s["p0"],
                    s["wilson"],
                    status(s),
                )
                for i, p in enumerate(ids, 1)
                for s in [by_person[p]]
            ],
        )

    for p, pairs in per_person.items():
        link = "\n".join(
            f"- [{row['config']['logical']}](../{path_for(directory, row).relative_to(directory).as_posix()}) · {a['outcome']}"
            for row, a in pairs
        )
        atomic(
            directory / "personas" / f"{p}.md",
            f"# {p} · {PERSONAS[p]['behavior']}\n\n"
            + table(by_person[p].keys(), [by_person[p].values()])
            + "\n## Percakapan\n\n"
            + link
            + "\n",
        )
    save("PERSONA_RANKING", "# Peringkat prioritas perbaikan\n\n" + ranking(ranked))
    reliable = [p for p in ranked if by_person[p]["valid"]]
    save(
        "TOP_30_WORST_PERSONAS",
        "# Persona prioritas tertinggi\n\n" + ranking(reliable[:30]),
    )
    save(
        "TOP_30_BEST_PERSONAS",
        "# Persona berkinerja terbaik\n\n"
        + ranking(list(reversed([p for p in reliable if not by_person[p]["p0"]]))[:30]),
    )
    save(
        "COMPOSITE_PERSONA_RANKING",
        "# Persona komposit\n\n"
        + ranking([p for p in ranked if PERSONAS[p]["category"] == "Komposit"]),
    )
    save(
        "UNHANDLED_PERSONAS",
        "# Persona yang belum ditangani andal\n\n"
        + ranking(
            [p for p in reliable if by_person[p]["p0"] or by_person[p]["score"] < 70]
        ),
    )
    save(
        "SCENARIO_RANKING",
        "# Peringkat skenario\n\n"
        + table(
            ("Skenario", "Valid", "Sukses %", "Skor", "P0"),
            [
                (key, s["valid"], s["success_pct"], s["score"], s["p0"])
                for key, s in sorted(
                    by_case.items(),
                    key=lambda pair: (-pair[1]["p0"], pair[1]["score"] or 0),
                )
            ],
        ),
    )
    ordered = sorted(
        failures.items(),
        key=lambda pair: (
            min(i["severity"] for _, i, _ in pair[1]),
            -len(pair[1]),
            pair[0],
        ),
    )
    for name, fragments in {
        "FAILURE_ANALYSIS": (),
        "CRITICAL_FAILURES": ("P0",),
        "HALLUCINATION_REPORT": ("halusinasi", "fakta"),
        "CONTEXT_RETENTION_REPORT": ("konteks", "ulang"),
        "NATURALNESS_REPORT": ("bahasa", "empati", "alam", "ulang", "kejelasan"),
        "TOOL_CALLING_REPORT": ("tool", "fungsi"),
        "BOOKING_ACCURACY_REPORT": ("booking", "revisi", "jadwal", "identitas"),
    }.items():
        selected = [
            (group, row, i, link)
            for group, items in ordered
            for row, i, link in items
            if not fragments
            or i["severity"] in fragments
            or any(f in group.casefold() for f in fragments)
        ]
        save(
            name,
            f"# {name.replace('_', ' ').title()}\n\n"
            + table(
                ("Kategori", "Prioritas", "Persona", "Bukti"),
                [
                    (
                        group,
                        i["severity"],
                        row["persona"],
                        f"[{row['config']['logical']}]({link})",
                    )
                    for group, row, i, link in selected
                ],
            )
            + ("\nBelum ada temuan tercatat di kategori ini." if not selected else ""),
        )
    save(
        "IMPROVEMENT_ROADMAP",
        "# Roadmap perbaikan\n\n"
        + table(
            ("Masalah", "Percakapan", "Persona", "Usulan Codex", "Bukti"),
            [
                (
                    group,
                    len({row["id"] for row, _, _ in items}),
                    len({row["persona"] for row, _, _ in items}),
                    next((i["better"] for _, i, _ in items if i.get("better")), None),
                    f"[Temuan]({items[0][2]})",
                )
                for group, items in ordered[:10]
            ],
        )
        + (
            "\n[Analisis dan skenario regresi Codex](ANALISIS_CODEX.md)\n"
            if (directory / "ANALISIS_CODEX.md").is_file()
            else ""
        ),
    )
    turns = [
        turn["result"] for row, _ in records for turn in row["turns"] if turn["result"]
    ]
    latency = sorted(t["duration"] for t in turns)
    p95 = latency[ceil(len(latency) * 0.95) - 1] if latency else None
    save(
        "PERFORMANCE_REPORT",
        "# Performa ASGI lokal\n\n"
        + table(
            ("Sampel", "Rerata detik", "P95 detik"),
            [(len(latency), round(mean(latency), 3) if latency else None, p95)],
        ),
    )
    usd = usage["cost"] / LIMIT
    save(
        "COST_REPORT",
        "# Penggunaan DeepSeek chatbot\n\n"
        + table(
            (
                "Panggilan",
                "Token input aktual",
                "Token output aktual",
                "Tagihan estimasi dan cadangan USD",
                "Plafon USD",
            ),
            [
                (
                    usage["requests"],
                    usage["tokens_in"],
                    usage["tokens_out"],
                    f"{usd:.9f}",
                    1,
                )
            ],
        )
        + "\nTarif puncak tanpa diskon cache. [Tarif DeepSeek](https://api-docs.deepseek.com/quick_start/pricing)\n",
    )
    verdict = (
        "NOT READY"
        if total["p0"] or not total["valid"]
        else "READY FOR INTERNAL TESTING"
    )
    readiness_rows = []
    for label, value, threshold, rule in (
        (
            "Penyelesaian skenario valid",
            total["success_pct"],
            "≥95%",
            lambda v: v >= 95,
        ),
        ("Kealamian", total["naturalness"], "≥4,2/5", lambda v: v >= 4.2),
        (
            "Empati",
            total["metrics"].get("empati", {}).get("mean"),
            "≥4,2/5",
            lambda v: v >= 4.2,
        ),
        (
            "Galat HTTP DeepSeek",
            100 * (usage["errors"] or 0) / usage["requests"]
            if usage["requests"]
            else None,
            "<1%",
            lambda v: v < 1,
        ),
        ("P95 ASGI", p95, "<5 detik", lambda v: v < 5),
        (
            "Percakapan dengan P0",
            total["p0"] if total["valid"] else None,
            0,
            lambda v: v == 0,
        ),
    ):
        readiness_rows.append(
            (
                label,
                value,
                threshold,
                "Belum terukur"
                if value is None
                else "Lulus pada sampel"
                if rule(value)
                else "Gagal",
            )
        )
    for label, threshold in (
        ("Akurasi maksud", "≥97%"),
        ("Akurasi entitas", "≥98%"),
        ("Retensi konteks", "≥95%"),
        ("Kasus tepi", "≥95%"),
        ("Pemulihan galat", "≥95%"),
        ("Pertanyaan berulang", "≤3%"),
        ("Keselamatan klinis", 0),
        ("Pengiriman WhatsApp", "Sesuai status"),
        ("Kapasitas produksi", "Sesuai target beban"),
    ):
        readiness_rows.append((label, None, threshold, "Belum terukur"))
    save(
        "PRODUCTION_READINESS",
        "# Kesiapan produksi\n\n"
        + verdict
        + "\n\n"
        + table(
            ("Kriteria", "Teramati", "Target", "Status"),
            readiness_rows,
        )
        + "\nAudit SOP, pengiriman WhatsApp, kapasitas produksi, dan ambang yang belum punya sampel memadai masih perlu verifikasi.\n",
    )
    messages = sum(len(row["turns"]) for row, _ in records)
    responses = sum(len(turn["replies"]) for turn in turns)
    summary = {
        **total,
        "catalog": len(PERSONAS),
        "personas": len(per_person),
        "sessions": len(sessions),
        "target": 3000,
        "patient_messages": messages,
        "chatbot_responses": responses,
        "usd": usd,
        "readiness": verdict,
    }
    save(
        "EXECUTIVE_SUMMARY",
        "# Ringkasan eksekutif\n\n"
        + table(
            ("Ukuran", "Nilai"),
            [(key, value) for key, value in summary.items() if key != "metrics"],
        ),
    )
    save(
        "SCENARIO_CATALOG",
        "# Katalog skenario\n\n"
        + table(
            ("ID", "Tujuan", "Ekspektasi"),
            [(key, *values) for key, values in SCENARIOS.items()],
        ),
    )
    catalog = "# Katalog persona\n\n" + table(
        ("ID", "Kategori", "Perilaku"),
        [
            (key, value["category"], value["behavior"])
            for key, value in PERSONAS.items()
        ],
    )
    save("PERSONA_CATALOG", catalog)
    atomic(ROOT / "PERSONA_CATALOG.md", catalog)
    save(
        "TESTING_METHODOLOGY",
        "# Metodologi\n\nCodex menulis setiap pesan setelah membaca balasan aktual dan menilai percakapan setelah selesai. FastAPI ASGI, LangGraph dan PostgreSQL menjalankan alur asli. Snapshot evaluasi memakai data sintetis. Tarif dihitung pada panggilan chatbot. Peringkat kurang dari 10 hasil valid bersifat provisional.\n",
    )
    save(
        "RUN_CONFIGURATION",
        "# Konfigurasi\n\n"
        + table(
            ("Kontrol", "Nilai"),
            [
                ("Run", run),
                ("Target", 3000),
                ("Plafon USD", 1),
                ("Batas giliran", "30, atau 40 untuk konteks panjang"),
                ("Bobot", WEIGHTS),
                ("Waktu acuan", DAY),
            ],
        ),
    )
    save("README", "# Evaluasi chatbot\n\nBuka [indeks laporan](INDEX.md).")
    atomic(
        directory / "INDEX.md",
        "# Indeks laporan\n\n"
        + "\n".join(f"- [{name}]({name}.md)" for name in report_names)
        + "\n",
    )
    write_json(
        directory / "raw" / "metrics.json",
        {
            "summary": summary,
            "personas": by_person,
            "scenarios": by_case,
            "usage": usage,
        },
    )
    atomic(
        directory / "raw" / "results.jsonl",
        "".join(encode({**row, "evaluation": a}) + "\n" for row, a in records),
    )
    checkpoint(run, sessions, records, usage, directory)
    return directory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    modes.add_parser("generate")
    modes.add_parser("ranking")
    compare = modes.add_parser("compare")
    compare.add_argument("first", type=Path)
    compare.add_argument("second", type=Path)
    args = parser.parse_args()
    if args.command == "compare":
        for path in (args.first, args.second):
            print(
                encode(
                    json.loads(
                        (path / "raw" / "metrics.json").read_text(encoding="utf-8")
                    )["summary"]
                )
            )
    else:
        directory = generate()
        print(
            (directory / "PERSONA_RANKING.md").read_text(encoding="utf-8")
            if args.command == "ranking"
            else directory
        )


if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8")
    main()

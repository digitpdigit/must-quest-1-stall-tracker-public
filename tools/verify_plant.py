"""Check CSV + stage rules against sample/planted_answers.md (no Excel)."""

from __future__ import annotations

import csv
import re
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AS_OF = date(2026, 12, 1)
N = 7

INCLUDE = {
    "hired": "no",
    "rejected": "no",
    "withdrawn": "no",
    "Applied": "yes",
    "Screen": "yes",
    "Interview": "yes",
    "Offer": "yes",
}
URGENCY = {"Interview": 1, "Offer": 1, "Screen": 2, "Applied": 3}
ACTION = {
    "Applied": "Ask if the candidate is still interested.",
    "Screen": "Offer two times for a call.",
    "Interview": "Send the pending slot or the pending feedback.",
    "Offer": "Ask for a decision date.",
}


def parse_moved(raw: str):
    raw = (raw or "").strip()
    if not raw or raw.lower() == "n/a":
        return None
    return datetime.strptime(raw, "%Y-%m-%d").date()


def classify(rec: dict) -> tuple[str, dict | None]:
    stage = rec["Status"]
    moved = parse_moved(rec["StatusChanged"])
    inc = INCLUDE.get(stage)
    if moved is None:
        return "error", {"id": rec["CandidateID"], "reason": "last-move date missing or not a date"}
    if inc is None:
        return "error", {"id": rec["CandidateID"], "reason": "unknown stage"}
    days = (AS_OF - moved).days
    if inc == "yes" and days >= N:
        return "stall", {
            "id": rec["CandidateID"],
            "stage": stage,
            "days": days,
            "action": ACTION[stage],
            "urg": URGENCY[stage],
        }
    return "off", {"id": rec["CandidateID"]}


def parse_planted():
    text = (ROOT / "sample" / "planted_answers.md").read_text(encoding="utf-8")
    follow = re.findall(
        r"^\| (\d+) \| (STALL-\d+) \| (\w+) \| (\d+) \| (.+?) \|$",
        text,
        re.M,
    )
    follow = [
        {"rank": int(a), "id": b, "stage": c, "days": int(d), "action": e}
        for a, b, c, d, e in follow
    ]
    must_block = text.split("## Must not appear on Follow-up")[1].split("## Data errors")[0]
    off = re.findall(r"^\| ((?:RECENT|TERM|ERR)-[^\s|]+) \|", must_block, re.M)
    errors = re.findall(
        r"^\| (ERR-[^\s|]+) \| (last-move date missing or not a date|unknown stage) \|$",
        text,
        re.M,
    )
    return follow, off, errors


def main() -> int:
    with (ROOT / "sample" / "hiring_board.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    stalls, offs, errors = [], [], []
    for rec in rows:
        kind, payload = classify(rec)
        if kind == "stall":
            stalls.append(payload)
        elif kind == "error":
            errors.append(payload)
        else:
            offs.append(payload["id"])
    stalls.sort(key=lambda r: (r["urg"], -r["days"], r["id"]))
    plant_f, plant_off, plant_err = parse_planted()
    got_ids = [s["id"] for s in stalls]
    exp_ids = [s["id"] for s in plant_f]
    print(f"CSV rows: {len(rows)}")
    print(f"stalls {len(stalls)} expected {len(plant_f)}")
    print(f"off {len(offs)} expected {len(plant_off)}")
    print(f"errors {len(errors)} expected {len(plant_err)}")
    ok = True
    if got_ids != exp_ids:
        print("RANK/ID MISMATCH")
        for i, (g, e) in enumerate(zip(got_ids, exp_ids), 1):
            if g != e:
                print(f"  rank {i}: got {g} expected {e}")
                ok = False
        if len(got_ids) != len(exp_ids):
            ok = False
            print(" extra", set(got_ids) - set(exp_ids), "missing", set(exp_ids) - set(got_ids))
    else:
        for s, p in zip(stalls, plant_f):
            if s["days"] != p["days"] or s["action"] != p["action"] or s["stage"] != p["stage"]:
                print("ROW MISMATCH", s, p)
                ok = False
    not_follow = set(offs) | {e["id"] for e in errors}
    if not_follow != set(plant_off):
        print(
            "MUST-NOT-APPEAR mismatch extra",
            not_follow - set(plant_off),
            "missing",
            set(plant_off) - not_follow,
        )
        ok = False
    err_ids = [e["id"] for e in errors]
    exp_err = [a for a, _ in plant_err]
    if err_ids != exp_err and set(err_ids) != set(exp_err):
        print("ERR mismatch", err_ids, exp_err)
        ok = False
    # Scenario B
    rec5 = next(r for r in rows if r["CandidateID"] == "STALL-05")
    rec5 = dict(rec5)
    rec5["StatusChanged"] = "2026-11-28"
    k, p = classify(rec5)
    print(f"Scenario B STALL-05 -> {k} (want off/not stall)")
    if k == "stall":
        ok = False
    # Scenario C
    rec3 = next(r for r in rows if r["CandidateID"] == "STALL-03")
    days3 = (AS_OF - parse_moved(rec3["StatusChanged"])).days
    print(f"Scenario C STALL-03 Screen {days3}d would leave if include=no")
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

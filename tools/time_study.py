"""Summarise the time-saved study (submission/time-study/results.csv) into a Markdown table.

    .venv/bin/python tools/time_study.py submission/time-study/results.csv

Columns: person, role, set, method (manual|disconfirm), minutes, interviews, contradicting_cited, contradicting_gold,
verdict_h1..h3, gut_h1..h3, notes. Times are compared per interview because Set A has 5 interviews and Set B has 4.
"""
from __future__ import annotations

import csv
import statistics
import sys
from collections import defaultdict


def main(path: str) -> None:
    rows = [r for r in csv.DictReader(open(path)) if r.get("person")]
    if not rows:
        sys.exit("results.csv has no rows yet")
    by_person = defaultdict(dict)
    for r in rows:
        by_person[r["person"]][r["method"].strip().lower()] = r

    out = ["| Person | Role | Manual (set, min/interview) | Disconfirm (set, min/interview) | Saving | Contradicting found: manual / tool | Verdicts changed from gut call |",
           "|---|---|---|---|---|---|---|"]
    savings, rec_m, rec_t, moved, total_verdicts = [], [], [], 0, 0
    for p, d in sorted(by_person.items()):
        m, t = d.get("manual"), d.get("disconfirm")
        if not (m and t):
            out.append(f"| {p} | incomplete | | | | | |")
            continue
        mpi = float(m["minutes"]) / int(m["interviews"])
        tpi = float(t["minutes"]) / int(t["interviews"])
        saving = 1 - tpi / mpi
        savings.append(saving)
        rm = int(m["contradicting_cited"]) / int(m["contradicting_gold"])
        rt = int(t["contradicting_cited"]) / int(t["contradicting_gold"])
        rec_m.append(rm); rec_t.append(rt)
        ch = sum(t[f"verdict_h{i}"].strip() != t[f"gut_h{i}"].strip() for i in (1, 2, 3))
        moved += ch; total_verdicts += 3
        out.append(f"| {p} | {m.get('role', '')} | {m['set']}: {mpi:.1f} | {t['set']}: {tpi:.1f} | {saving:+.0%} | "
                   f"{rm:.0%} / {rt:.0%} | {ch} of 3 |")
    if savings:
        out += ["", f"**Median time saving per interview: {statistics.median(savings):.0%}** "
                    f"(range {min(savings):.0%} to {max(savings):.0%}, n={len(savings)}). "
                    f"Contradicting-evidence recall, median: manual {statistics.median(rec_m):.0%}, Disconfirm {statistics.median(rec_t):.0%}. "
                    f"Verdicts that moved from the gut call after using Disconfirm: {moved} of {total_verdicts}.",
                "Counterbalanced: each person did one set by hand and the other with Disconfirm. Synthetic, short interviews; "
                "do not extrapolate to long real transcripts."]
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "submission/time-study/results.csv")

"""Make the quote verifier fire on purpose: feed it real, damaged, reworded and invented quotes.

    python -m eval.verifier_stress            # uses the local gpt-oss-20b (LM Studio) for paraphrases and inventions
    python -m eval.verifier_stress --no-llm   # mechanical cases only

In every recorded run the models quoted accurately, so `verify.locate_quote` never had to reject anything. This
script tests it directly on interviewee lines from all four synthetic sets (seeded, reproducible):

  exact      a contiguous span of the line                       -> should be accepted (exact)
  drop_word  the span with one word removed                      -> near-copy: accepting it as "approximate" is fine
  typo       the span with two letters swapped in one word       -> near-copy: accepting it as "approximate" is fine
  negated    the span with a negation added or removed           -> meaning changed: should be REJECTED
  swapped    the span with 2 content words replaced              -> meaning changed: should be REJECTED
  paraphrase same meaning in different words (local model)       -> should be REJECTED (not the speaker's words)
             (a "paraphrase" that mostly reuses the speaker's words, Jaccard >= 0.5, is counted as near_copy_by_model)
  invented   a plausible statement the speaker never made (local) -> must be REJECTED
  interviewer an exact interviewer line                          -> must be REJECTED as evidence (pipeline rule)

It also checks the property that matters most: whenever a quote is accepted, the text shown to the founder is the
transcript's own text, never the model's wording. Writes eval/results/verifier-stress-<timestamp>.json.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from disconfirm.verify import _norm, _strip_speaker, is_interviewer_line, locate_quote  # noqa: E402

ASK = Path.home() / ".claude/skills/local-model/scripts/ask_local.py"
SETS = ["shiftloop", "holdout", "long", "long_d"]
SWAPS = ["never", "always", "cheap", "expensive", "nobody", "everyone", "easy", "impossible", "daily", "rarely"]
NEG = [(" is ", " isn't "), (" was ", " wasn't "), (" do ", " don't "), (" would ", " wouldn't "), (" can ", " can't "),
       (" don't ", " do "), (" isn't ", " is "), (" wouldn't ", " would "), (" can't ", " can ")]


def sources(rng: random.Random, n: int) -> tuple[list[dict], list[dict]]:
    picks, interviewer = [], []
    for s in SETS:
        for p in sorted((ROOT / "samples" / s / "interviews").glob("*.txt")):
            lines = p.read_text().splitlines()
            for i, l in enumerate(lines, 1):
                body = _strip_speaker(l).strip()
                if is_interviewer_line(l):
                    if len(body.split()) >= 6:
                        interviewer.append({"set": s, "file": p.stem, "line": i, "lines": lines, "text": body})
                elif len(body.split()) >= 12:
                    picks.append({"set": s, "file": p.stem, "line": i, "lines": lines, "text": body})
    rng.shuffle(picks)
    rng.shuffle(interviewer)
    return picks[:n], interviewer[: max(10, n // 4)]


def span(rng: random.Random, text: str) -> str:
    w = text.split()
    k = min(len(w), rng.randint(9, 14))
    s = rng.randint(0, len(w) - k)
    return " ".join(w[s:s + k])


def drop_word(rng, q):
    w = q.split()
    del w[rng.randrange(1, len(w) - 1)]
    return " ".join(w)


def typo(rng, q):
    w = q.split()
    cands = [i for i, x in enumerate(w) if len(x) >= 5 and x.isalpha()]
    if not cands:
        return None
    i = rng.choice(cands)
    j = rng.randrange(1, len(w[i]) - 2)
    x = w[i]
    w[i] = x[:j] + x[j + 1] + x[j] + x[j + 2:]
    return " ".join(w)


def negate(rng, q):
    padded = f" {q} "
    opts = [(a, b) for a, b in NEG if a in padded]
    if not opts:
        return None
    a, b = rng.choice(opts)
    return padded.replace(a, b, 1).strip()


def swap(rng, q):
    w = q.split()
    cands = [i for i, x in enumerate(w) if len(x) >= 5 and x.isalpha()]
    if len(cands) < 2:
        return None
    for i in rng.sample(cands, 2):
        w[i] = rng.choice(SWAPS)
    return " ".join(w)


def llm_variants(items: list[dict]) -> dict[int, dict]:
    """One local-model call: a paraphrase and an invented statement per line. Plain text, tab-separated."""
    body = "\n".join(f"{n}\t{it['text']}" for n, it in enumerate(items))
    prompt = (
        "For each numbered interview quote below, write two things:\n"
        "1) PARAPHRASE: the same meaning, rewritten with mostly different words and a different sentence structure "
        "(as a note-taker would summarise it). Do not reuse the original phrasing.\n"
        "2) INVENTED: a different, plausible sentence the same restaurant owner might have said, about the same topic, "
        "that is NOT in the quote (new facts or numbers).\n"
        "Reply with one line per quote, exactly: number<TAB>paraphrase<TAB>invented. No header, nothing else.\n\n" + body)
    r = subprocess.run([sys.executable, str(ASK), prompt, "--effort", "low", "--max-tokens", "6000", "--temperature", "0.7"],
                       capture_output=True, text=True, timeout=1800)
    if r.returncode:
        sys.exit(f"local model failed: {r.stderr[-500:]}")
    sys.stderr.write(r.stderr)
    out = {"_raw": r.stdout}
    for line in r.stdout.splitlines():
        parts = [p.strip().strip('"') for p in line.split("\t")]
        if len(parts) >= 3 and parts[0].isdigit():
            out[int(parts[0])] = {"paraphrase": parts[1], "invented": parts[2]}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--no-llm", action="store_true")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    picks, ivs = sources(rng, a.n)
    for it in picks:
        it["quote"] = span(rng, it["text"])

    cases = []  # (kind, quote, item)
    for it in picks:
        cases.append(("exact", it["quote"], it))
        for kind, fn in (("drop_word", drop_word), ("typo", typo), ("negated", negate), ("swapped", swap)):
            q = fn(rng, it["quote"])
            if q and _norm(q) != _norm(it["quote"]):
                cases.append((kind, q, it))
    for it in ivs:
        cases.append(("interviewer", it["text"], it))
    raw_llm = ""
    if not a.no_llm:
        v, raws = {}, []
        for b in range(0, len(picks), 10):  # small batches: one long list makes the local model stop early
            got = llm_variants(picks[b:b + 10])
            raws.append(got.pop("_raw", ""))
            v.update({b + k: x for k, x in got.items()})
        raw_llm = "\n".join(raws)
        for n, it in enumerate(picks):
            for kind in ("paraphrase", "invented"):
                q = (v.get(n) or {}).get(kind)
                if not q:
                    continue
                if kind == "paraphrase":  # mostly the speaker's own words is a near-copy, not a paraphrase
                    a_, b_ = set(_norm(q).split()), set(_norm(it["text"]).split())
                    if len(a_ & b_) / max(len(a_ | b_), 1) >= 0.5:
                        kind = "near_copy_by_model"
                cases.append((kind, q, it))

    res = defaultdict(Counter)
    shown_not_source, examples = 0, defaultdict(list)
    for kind, q, it in cases:
        loc = locate_quote(q, it["lines"])
        if loc and any(is_interviewer_line(it["lines"][n - 1]) for n in range(loc[0], loc[1] + 1)):
            outcome = "rejected (interviewer line)"
        elif loc is None:
            outcome = "rejected"
        else:
            outcome = f"accepted ({loc[3]})"
            shown = loc[2]
            source = " ".join(_strip_speaker(l) for l in it["lines"][loc[0] - 1: loc[1]])
            if _norm(shown) not in _norm(source):
                shown_not_source += 1
        res[kind][outcome] += 1
        if len(examples[(kind, outcome)]) < 2:
            examples[(kind, outcome)].append({"quote": q[:160], "file": it["file"], "line": it["line"]})

    order = ["exact", "drop_word", "typo", "negated", "swapped", "near_copy_by_model", "paraphrase", "invented", "interviewer"]
    summary = {k: dict(res[k]) for k in order if k in res}
    print(f"{'case':<12} {'n':>4}  outcomes")
    for k in order:
        if k in res:
            print(f"{k:<12} {sum(res[k].values()):>4}  " + ", ".join(f"{o}: {c}" for o, c in res[k].most_common()))
    print(f"Accepted quotes whose displayed text is not the transcript's own text: {shown_not_source}")
    out = ROOT / "eval" / "results" / f"verifier-stress-{datetime.now():%Y%m%d-%H%M%S}.json"
    out.write_text(json.dumps({"seed": a.seed, "lines_sampled": len(picks), "sets": SETS, "summary": summary,
                               "accepted_but_displayed_text_not_source": shown_not_source,
                               "examples": {f"{k}|{o}": v for (k, o), v in examples.items()},
                               "local_model_raw_output": raw_llm}, indent=2))
    print(f"Saved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

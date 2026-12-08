"""Markdown decision log. Everything the founder decided, and what it was based on."""
from __future__ import annotations

from datetime import datetime

from .models import AnalysisResult, Hypothesis, Mapping, Verdict

LABELS = {"validated": "✅ Validated", "invalidated": "❌ Invalidated", "need_more_data": "🔍 Need more data"}


def decision_log(
    project: str,
    hypotheses: list[Hypothesis],
    res: AnalysisResult,
    mappings: list[Mapping],
    verdicts: dict[str, Verdict],
    names: dict[str, str],
    overrides: int,
    questions: list[dict[str, str]],
    stats: dict[str, str],
    predictions: dict[str, str] | None = None,
) -> str:
    predictions = predictions or {}
    out = [
        f"# Decision log: {project}",
        f"_Generated {datetime.now():%Y-%m-%d %H:%M} with Disconfirm. Verdicts and rationales were written by the founder; "
        "the agent only proposed evidence._",
        "",
        "## Summary",
        "| Hypothesis | Gut call before evidence | Founder verdict | Supporting | Contradicting |",
        "|---|---|---|---|---|",
    ]
    for h in hypotheses:
        ms = [m for m in mappings if m.hypothesis_id == h.id]
        v = verdicts.get(h.id)
        p = predictions.get(h.id)
        out.append(f"| **{h.id}** {h.text} | {LABELS[p] if p else '—'} | {LABELS[v.label] if v else '—'} | "
                   f"{sum(m.stance == 'supports' for m in ms)} | {sum(m.stance == 'contradicts' for m in ms)} |")
    called = [h.id for h in hypotheses if h.id in predictions and h.id in verdicts]
    if called:
        changed = [hid for hid in called if predictions[hid] != verdicts[hid].label]
        out += ["", f"The evidence changed the founder's mind on **{len(changed)} of {len(called)}** hypotheses "
                    f"they called before seeing it" + (f" ({', '.join(changed)})." if changed else ".")]
    agent_links = sum(m.source == "agent" for m in res.mappings)
    added = sum(m.source == "founder" for m in mappings)  # effective links: one later marked irrelevant isn't counted
    out += ["", f"The founder changed or rejected **{overrides}** of the agent's {agent_links} proposed evidence links"
                + (f", and added **{added}** piece(s) of evidence the agent missed." if added else "."), ""]

    for h in hypotheses:
        v = verdicts.get(h.id)
        out += [f"## {h.id}: {h.text}", ""]
        if h.id in predictions:
            out += [f"**Gut call before seeing evidence:** {LABELS[predictions[h.id]]}", ""]
        if v:
            out += [f"**Verdict:** {LABELS[v.label]}", "", f"**Founder's reasoning:** {v.rationale}"]
            if v.change_my_mind:
                out.append(f"\n**What would change my mind:** {v.change_my_mind}")
            out.append("")
        for stance, title in (("contradicts", "Contradicting evidence"), ("supports", "Supporting evidence")):
            ms = [m for m in mappings if m.hypothesis_id == h.id and m.stance == stance]
            out.append(f"### {title} ({len(ms)})")
            if not ms:
                out.append("_None._")
            for m in ms:
                o = res.observation(m.observation_id)
                if o:
                    out.append(f"- > \"{o.quote}\"  \n  — {names.get(o.transcript_id, o.speaker)}, line {o.line_start}. _{m.rationale}_"
                               + (" **(added by the founder)**" if m.source == "founder" else ""))
            out.append("")

    if res.leading_questions:
        out += ["## Interview quality: questions to rephrase next time", ""]
        for q in res.leading_questions:
            out.append(f"- **{names.get(q.transcript_id, q.transcript_id)}, line {q.line}** ({q.problem}): \"{q.question}\"  \n  → {q.rewrite}")
        out.append("")

    if questions:
        out += ["## Next interview guide", ""]
        for q in questions:
            warn = f" ⚠️ {q['warning']}" if q.get("warning") else ""
            out.append(f"- **[{q['hypothesis_id']}]** {q['question']}{warn}  \n  _{q['why']}_")
        out.append("")

    out += ["## Run details", ""] + [f"- {k}: {v}" for k, v in stats.items()]
    if res.rejected_quotes:
        out.append(f"- Quotes discarded because they were not found in the transcripts: {res.rejected_quotes}")
    if res.errors:
        out.append("- Errors: " + "; ".join(res.errors))
    return "\n".join(out) + "\n"

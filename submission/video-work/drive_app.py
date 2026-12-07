"""Drive the Disconfirm demo in headless Chromium and record it at 1920x1080.

usage: drive_app.py <base_url> <out_dir> [--record]
Writes out_dir/app.mp4 and out_dir/marks.json (scene start/end seconds) and out_dir/board.json.
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from recorder import Recorder  # noqa: E402

BASE, OUT = sys.argv[1], Path(sys.argv[2])
RECORD = "--record" in sys.argv
OUT.mkdir(parents=True, exist_ok=True)

WHY = {
    "H1": "Split. Marco, Tom and Sanjay's managers lose hours every week, but Aicha spends about 20 minutes and Lea 15. It depends on team size and how fixed the hours are.",
    "H2": "Marco, Tom and Sanjay each had a swap get lost in the chat, with a real cost: a double-booked shift, a short kitchen, a payroll error. Aicha says the chat works fine for her.",
    "H3": "Only Sanjay would pay, and he already stopped a paid scheduling app because staff didn't want to use it. Marco: \"30 euros is a lot when my margin is four percent.\" Aicha won't add a subscription for something that already works.",
}
MIND = {"H1": "Five more owners with 10+ staff.", "H2": "", "H3": "Three owners still paying after a free trial."}
VERDICT = {"H1": "Need more data", "H2": "Validated", "H3": "Invalidated"}

CURSOR_JS = """
(() => {
  const add = () => {
    if (document.getElementById('__cur')) return;
    const s = document.createElement('style');
    s.textContent = `#__cur{position:fixed;left:0;top:0;width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:50%;
      background:rgba(255,255,255,.92);box-shadow:0 0 0 2px rgba(11,11,15,.55),0 4px 14px rgba(0,0,0,.5);
      z-index:2147483647;pointer-events:none;transition:transform .12s ease}
      #__cur.down{transform:scale(.7)}
      [data-testid="stToolbarActions"],[data-testid="stMainMenu"],[data-testid="stAppDeployButton"],[data-testid="stDecoration"],[data-testid="stStatusWidget"],.stDeployButton{display:none!important}`;
    document.documentElement.appendChild(s);
    const c = document.createElement('div'); c.id = '__cur'; c.style.transform = 'translate(-100px,-100px)';
    document.documentElement.appendChild(c);
    let x = -100, y = -100, d = false;
    const draw = () => { c.style.transform = `translate(${x}px,${y}px) scale(${d ? .7 : 1})`; };
    addEventListener('mousemove', e => { x = e.clientX; y = e.clientY; draw(); }, true);
    addEventListener('mousedown', () => { d = true; draw(); }, true);
    addEventListener('mouseup', () => { d = false; draw(); }, true);
  };
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', add); else add();
})();
"""

marks: dict[str, list[float]] = {}
PAGE = None


def nap(sec):
    """Wait while Playwright keeps pumping events. time.sleep() would stall the CDP screencast
    (frames need an ack, which is only sent while Playwright runs), so the video would lag and freeze."""
    PAGE.wait_for_timeout(sec * 1000)


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1.5)
        ctx.add_init_script(CURSOR_JS)
        page = ctx.new_page()
        global PAGE
        PAGE = page
        rec = Recorder(page, OUT / "frames") if RECORD else None
        cur = {"x": 640.0, "y": 360.0}

        def now():
            return rec.mark() if rec else time.time() - t_start

        def begin(sid):
            marks[sid] = [now(), None]

        def end(sid):
            marks[sid][1] = now()

        def move_to(loc, dy=0.0):
            loc.scroll_into_view_if_needed()
            bb = loc.bounding_box()
            x, y = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2 + dy
            page.mouse.move(x, y, steps=22)
            cur.update(x=x, y=y)
            nap(0.25)

        def click(loc, pause=0.6):
            move_to(loc)
            page.mouse.down(); nap(0.08); page.mouse.up()
            nap(pause)

        def settle(t=1.2):
            nap(t)
            page.wait_for_load_state("networkidle")

        def smooth_scroll(px, steps=30, dt=0.03):
            for _ in range(steps):
                page.mouse.wheel(0, px / steps); nap(dt)

        def scroll_to(loc, frac=0.35, steps=30):
            """Glide so the element's top sits at `frac` of the viewport height (no jump, no overshoot)."""
            top = loc.evaluate("e => e.getBoundingClientRect().top")
            smooth_scroll(top - frac * 720, steps=steps)
            nap(0.35)

        def park_beside(loc, side="left"):
            """Point at an element from just outside it, so the cursor never covers the text being read."""
            bb = loc.bounding_box()
            x = max(bb["x"] - 30, 14) if side == "left" else min(bb["x"] + bb["width"] + 30, 1266)
            y = bb["y"] + min(bb["height"] / 2, 34)
            page.mouse.move(x, y, steps=22)
            cur.update(x=x, y=y)
            nap(0.25)

        def set_sidebar(open_, visible=True):
            if open_:
                btn = page.locator('[data-testid="stExpandSidebarButton"]').first
            else:
                page.locator('[data-testid="stSidebar"]').first.hover()   # the collapse button only shows on hover
                nap(0.4)
                btn = page.locator('[data-testid="stSidebarCollapseButton"] button').first
            if visible:
                click(btn, pause=0.9)
            else:
                btn.click(); nap(0.8)

        def button(name):
            return page.get_by_role("button", name=re.compile(re.escape(name))).first

        def radio_option(group, label):
            return group.locator("label").filter(has_text=re.compile(re.escape(label))).first

        page.goto(BASE, wait_until="networkidle")
        page.wait_for_selector("text=What do you believe about your customers?", timeout=30000)
        nap(1.5)
        set_sidebar(False, visible=False)   # the sidebar takes a quarter of the width; keep it closed on camera
        page.wait_for_selector('[data-testid="stExpandSidebarButton"]', timeout=10000)
        global t_start
        t_start = time.time()
        if rec:
            rec.start()
        page.mouse.move(cur["x"], cur["y"])
        nap(0.8)

        # ---------------- s02: checkpoint 1
        begin("s02")
        click(button("Try the sample"), pause=1.5)
        settle(1.0)
        smooth_scroll(260); nap(1.2)
        move_to(page.locator('[data-testid="stDataFrame"], [data-testid="stDataEditor"], [data-testid="stDataFrameResizable"]').first)
        nap(1.5)
        click(button("Approve hypotheses"), pause=1.5)
        settle(1.0)
        end("s02")

        # ---------------- s03: load interviews, gut call, analyse
        begin("s03")
        click(button("Use sample interviews"), pause=1.2)
        settle(0.8)
        radios = page.locator('[data-testid="stRadio"]')
        for hid in ("H1", "H2", "H3"):
            grp = radios.filter(has_text=re.compile(rf"\b{hid}\b")).first
            grp.scroll_into_view_if_needed()
            click(radio_option(grp, "Validated"), pause=0.5)
        nap(0.6)
        set_sidebar(True)
        park_beside(page.locator('[data-testid="stSidebar"] [data-testid="stSelectbox"]').first, side="right")
        nap(2.2)
        set_sidebar(False)
        marks["s03_analyse_click"] = [now(), None]
        click(button("Analyse interviews"), pause=0.3)
        page.wait_for_selector("text=Evidence board", timeout=240000)
        marks["s03_analyse_click"][1] = now()
        page.mouse.move(1240, 400, steps=6)
        page.mouse.wheel(0, -20000)   # the board renders mid-page; start s04 at the top (metrics row)
        settle(1.5)
        end("s03")

        # ---------------- s04: evidence board
        begin("s04")
        page.mouse.move(1248, 300, steps=15)   # right margin, beside the metrics row
        nap(2.5)  # metrics row
        exp1 = page.locator('[data-testid="stExpander"]').filter(has_text="H1").first
        first_card = exp1.locator(".q-card").first
        scroll_to(first_card, 0.30, steps=30)
        park_beside(first_card)
        nap(2.5)
        smooth_scroll(320, steps=40); nap(2.0)
        page.mouse.move(40, 360, steps=10)
        smooth_scroll(-10000, steps=40); nap(0.8)
        disc = page.locator('[data-testid="stMetric"]').filter(has_text="Quotes discarded").first
        tip = disc.locator('[data-testid="stTooltipHoverTarget"]').last
        move_to(tip if tip.count() else disc)
        nap(3.0)
        end("s04")

        # Collect the board for choosing an honest override.
        board = page.evaluate("""() => [...document.querySelectorAll('[data-testid="stExpander"]')].map(e => ({
            title: (e.querySelector('summary')||e).innerText.split('\\n')[0],
            cards: [...e.querySelectorAll('.q-card')].map(c => ({ quote: c.innerText,
                caption: (c.parentElement.closest('[data-testid="stVerticalBlock"]')||c).innerText.slice(0, 600) }))
        }))""")
        (OUT / "board.json").write_text(json.dumps(board, indent=2))

        # ---------------- s05: the founder's own leading questions
        begin("s05")
        lead = page.get_by_text(re.compile("Your interview technique")).first
        page.mouse.move(40, 360, steps=10)
        scroll_to(lead, 0.10, steps=45)
        nap(1.2)
        q15 = page.get_by_text(re.compile("Would you pay 30 euros a month")).first
        if q15.count():
            top = q15.evaluate("e => e.getBoundingClientRect().top")
            if not 180 < top < 420:
                scroll_to(q15, 0.40, steps=20)
            park_beside(q15)
        nap(3.5)
        end("s05")

        # ---------------- s06: override one link (checkpoint 2)
        begin("s06")
        target = pick_override(page)
        marks["s06_target"] = [0, 0]
        (OUT / "override.json").write_text(json.dumps(target, indent=2))
        exp = page.locator('[data-testid="stExpander"]').filter(has_text=target["hid"]).first
        card_block = exp.locator('[data-testid="stHorizontalBlock"]').filter(has_text=target["needle"]).first
        card_block.scroll_into_view_if_needed(); smooth_scroll(-200, steps=12); nap(0.6)
        park_beside(card_block.locator(".q-card").first)
        nap(1.5)
        click(card_block.locator("label").filter(has_text="Not relevant").first, pause=1.5)
        settle(0.8)
        end("s06")

        # H1 and H2 verdicts (shown as a fast cut), then H3 on camera.
        begin("s06b_fast")
        for hid in ("H1", "H2"):
            save_verdict(page, hid, click, move_to, fast=True)
        end("s06b_fast")

        # ---------------- s07: H3 verdict
        begin("s07")
        save_verdict(page, "H3", click, move_to, fast=False)
        end("s07")

        # ---------------- s08: decision log + next-interview guide
        begin("s08")
        click(button("Continue to decision log"), pause=1.0)
        settle(1.0)
        page.wait_for_selector("text=Decision log", timeout=30000)
        nap(1.2)
        mind = page.get_by_text(re.compile("changed the founder's mind")).first
        if mind.count():
            mind.scroll_into_view_if_needed()
            park_beside(mind)
        nap(2.5)
        click(button("Draft my next interview guide"), pause=0.5)
        # Wait for the guide's own heading: a plain text match would also hit the button "Draft my next interview guide".
        guide = page.locator("h2").filter(has_text="Next interview guide").first
        guide.wait_for(state="visible", timeout=180000)
        settle(1.0)
        page.mouse.move(1250, 380, steps=6)
        scroll_to(guide, 0.08, steps=45)
        nap(3.0)
        end("s08")

        if rec:
            rec.stop()
        (OUT / "marks.json").write_text(json.dumps(marks, indent=2))
        md = page.evaluate("() => document.body.innerText")
        (OUT / "final_text.txt").write_text(md)
        ctx.close(); b.close()
        if rec:
            rec.finish(OUT / "app.mp4")
        print(json.dumps(marks, indent=1))


def save_verdict(page, hid, click, move_to, fast):
    exp = page.locator('[data-testid="stExpander"]').filter(has_text=hid).first
    if exp.get_attribute("open") is None and not exp.locator("textarea").first.is_visible():
        click(exp.locator("summary").first, pause=0.6)
    verdict_grp = exp.locator('[data-testid="stRadio"]').filter(has_text="Verdict").first
    verdict_grp.scroll_into_view_if_needed()
    page.mouse.wheel(0, -160); nap(0.4)
    click(verdict_grp.locator("label").filter(has_text=VERDICT[hid]).first, pause=0.5 if fast else 1.0)
    ta = exp.locator("textarea").first
    click(ta, pause=0.2)
    aside(page, ta)
    ta.press_sequentially(WHY[hid], delay=0 if fast else 18)
    if MIND[hid]:
        inp = exp.locator('input[type="text"]').last
        click(inp, pause=0.2)
        aside(page, inp)
        inp.press_sequentially(MIND[hid], delay=0 if fast else 25)
    nap(0.3 if fast else 0.8)
    click(exp.get_by_role("button", name="Save verdict").first, pause=1.5 if not fast else 1.0)
    page.wait_for_load_state("networkidle")
    nap(0.5)


def aside(page, loc):
    """Move the cursor just right of a field so it doesn't cover the text being typed."""
    bb = loc.bounding_box()
    page.mouse.move(min(bb["x"] + bb["width"] + 24, 1266), bb["y"] + 18, steps=12)


def pick_override(page):
    """Pick a link our gold labels say belongs to a DIFFERENT hypothesis (H3 price vs H1/H2 time/pain).
    The H1/H2 overlap is excluded because those links are arguable. This keeps the on-screen override honest."""
    gold = json.loads((Path("/Users/ishaansingh/disconfirm/samples/shiftloop/gold.json")).read_text())
    texts = {p.stem: p.read_text().splitlines() for p in Path("/Users/ishaansingh/disconfirm/samples/shiftloop/interviews").glob("*.txt")}
    labels = {}
    for g in gold["evidence"]:
        n = next(i + 1 for i, l in enumerate(texts[g["transcript"]]) if g["anchor"].lower() in l.lower())
        labels.setdefault((g["transcript"], n), set()).add(g["hypothesis"])
    info = page.evaluate("""() => [...document.querySelectorAll('[data-testid="stExpander"]')].flatMap(e => {
        const title = (e.querySelector('summary')||e).innerText;
        const hid = (title.match(/\\bH\\d\\b/)||[''])[0];
        return [...e.querySelectorAll('[data-testid="stHorizontalBlock"]')].filter(b => b.querySelector('.q-card')).map(b => ({
            hid, text: b.innerText }));
    })""")
    # Prefer removing a SUPPORTING link: on camera, overriding evidence against yourself looks like the very bias
    # Disconfirm exists to fight, even when the gold labels say the link is off-topic.
    # Only SUPPORTING links are candidates: removing a link that argues against the founder would be the very bias
    # Disconfirm exists to fight, even when the gold labels file it under another hypothesis. No candidate -> re-run.
    info = [c for c in info if c["text"].lstrip().upper().startswith("SUPPORTS")]
    for c in info:
        m = re.search(r"(\d\d [a-z ]+?) · line (\d+)", c["text"])
        if not m:
            continue
        tid, line = m.group(1).replace(" ", "_"), int(m.group(2))
        hs = labels.get((tid, line), set())
        if not hs or c["hid"] in hs:
            continue
        cross = ("H3" in hs) != (c["hid"] == "H3")   # price <-> time/pain mismatch only
        if cross:
            q = re.search(r"[“\"](.{12,40})", c["text"])
            return {"hid": c["hid"], "needle": q.group(1)[:28] if q else c["text"][:28], "gold": sorted(hs),
                    "where": f"{tid} line {line}", "text": c["text"][:300]}
    # Rule 2: an unlabelled opinion about the idea itself, linked to a time/pain hypothesis (it says nothing about either).
    opinion = re.compile(r"nice idea|good idea|would be nice|I would try it", re.I)
    for c in info:
        m = re.search(r"(\d\d [a-z ]+?) · line (\d+)", c["text"])
        if not m or c["hid"] not in ("H1", "H2"):
            continue
        tid, line = m.group(1).replace(" ", "_"), int(m.group(2))
        quote = c["text"].split("\n")
        qline = next((l for l in quote if l.startswith("“")), "")
        if (tid, line) not in labels and opinion.search(qline):
            return {"hid": c["hid"], "needle": qline[1:29], "gold": [], "where": f"{tid} line {line}",
                    "why": "opinion about the idea, says nothing about this hypothesis", "text": c["text"][:300]}
    Path(OUT / "board_cards.json").write_text(json.dumps(info, indent=1)); raise SystemExit("NO_CLEAR_OFF_TOPIC_LINK")


if __name__ == "__main__":
    main()

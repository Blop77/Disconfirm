"""Record the landing-page scenes (s01 hero, s09 measured results, s10 close) at 1920x1080.

usage: record_site.py <url> <out_dir>
Writes out_dir/site.mp4 and out_dir/site_marks.json (scene start/end seconds).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from recorder import Recorder  # noqa: E402

URL, OUT = sys.argv[1], Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
marks: dict[str, list[float]] = {}


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1.5)
        page = ctx.new_page()
        nap = lambda s: page.wait_for_timeout(s * 1000)  # keeps the screencast pumping (see drive_app.nap)

        def y_of(sel):
            return page.evaluate(f"() => document.querySelector({json.dumps(sel)}).getBoundingClientRect().top + scrollY")

        def jump(y):
            page.evaluate(f"() => window.scrollTo({{top: {y}, behavior: 'instant'}})")
            nap(0.8)

        def glide(to_y, seconds):
            """Ease-in-out scroll from the current position to to_y over `seconds`."""
            page.evaluate("""([to, ms]) => new Promise(res => {
                const from = scrollY, t0 = performance.now();
                const step = now => { const k = Math.min(1, (now - t0) / ms), e = k < .5 ? 2*k*k : 1 - Math.pow(-2*k + 2, 2) / 2;
                  window.scrollTo({top: from + (to - from) * e, behavior: 'instant'}); k < 1 ? requestAnimationFrame(step) : res(); };
                requestAnimationFrame(step); })""", [to_y, seconds * 1000])

        page.goto(URL, wait_until="networkidle")
        page.evaluate("() => document.fonts.ready")
        page.mouse.move(-10, -10)
        nap(1.5)
        rec = Recorder(page, OUT / "frames")
        rec.start()
        nap(0.5)

        # s01: hero, then glide to "Founders don't lack interviews..."
        marks["s01"] = [rec.mark(), None]
        nap(5.0)
        glide(y_of("#problem") - 40, 3.0)
        nap(7.0)
        marks["s01"][1] = rec.mark()

        # s09: measured table, the caveat, then the free-provider cards
        jump(y_of("#numbers") - 24)
        nap(0.6)
        marks["s09"] = [rec.mark(), None]
        nap(6.0)
        glide(y_of("#numbers .results") - 90, 2.0)
        nap(6.0)
        glide(y_of("#numbers .caveat") - 360, 2.0)
        nap(5.0)
        glide(y_of("ul.providers") - 200, 2.5)
        nap(5.0)
        marks["s09"][1] = rec.mark()

        # s10: closing call to action
        jump(y_of("section.cta") - 160)
        nap(0.6)
        marks["s10"] = [rec.mark(), None]
        nap(8.0)
        marks["s10"][1] = rec.mark()

        rec.stop()
        ctx.close(); b.close()
        rec.finish(OUT / "site.mp4")
        (OUT / "site_marks.json").write_text(json.dumps(marks, indent=2))
        print(json.dumps(marks))


if __name__ == "__main__":
    main()

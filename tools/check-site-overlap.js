// Layout check for site/index.html: paste into the browser console (or a JS runner) on the page.
// It jumps every GSAP animation to its end state, then reports overlapping text boxes and horizontal overflow.
// Lines inside the same <h1>/<h2> are skipped: the headline leading is tight on purpose.
// Run it at 375, 768, 1024, 1280 and 1440 px wide. Expected: overlapCount 0, horizontalOverflow 0.
(async () => {
  window.scrollTo(0, 0);
  await new Promise(r => setTimeout(r, 800));
  if (window.ScrollTrigger) ScrollTrigger.getAll().forEach(st => { if (st.animation) st.animation.progress(1); });
  if (window.gsap) {
    gsap.globalTimeline.getChildren(true, true, false).forEach(t => t.progress(1));
    gsap.killTweensOf(".board"); gsap.set(".board", { y: 0 });
    gsap.set(".nav", { yPercent: 0 });
  }
  await new Promise(r => setTimeout(r, 300));
  window.scrollTo(0, 0);
  
  const items = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) {
    if (!n.textContent.trim()) continue;
    const el = n.parentElement;
    if (el.closest("script,style,.grain")) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === "hidden" || cs.display === "none" || el.closest(".empty:not(.show)")) continue;
    if (!el.offsetParent && cs.position !== "fixed") continue; // inside a display:none ancestor
    const r = document.createRange(); r.selectNodeContents(n);
    for (const b of r.getClientRects()) if (b.width > 1 && b.height > 1) items.push({ el, b, t: n.textContent.trim().slice(0, 36) });
  }
  const hits = [];
  for (let i = 0; i < items.length; i++) for (let j = i + 1; j < items.length; j++) {
    const A = items[i], B = items[j];
    if (A.el === B.el || A.el.contains(B.el) || B.el.contains(A.el)) continue;
    if (A.el.closest(".nav") || B.el.closest(".nav")) continue; // fixed nav is measured at scroll 0 only
    const hA = A.el.closest("h1,h2"), hB = B.el.closest("h1,h2"); if (hA && hA === hB) continue;
    const w = Math.min(A.b.right, B.b.right) - Math.max(A.b.left, B.b.left);
    const h = Math.min(A.b.bottom, B.b.bottom) - Math.max(A.b.top, B.b.top);
    if (w > 2 && h > 2) hits.push(`"${A.t}" × "${B.t}" (${Math.round(w)}×${Math.round(h)}px)`);
  }
  // separately: does anything sit under the fixed nav at the top of the page?
  const nav = document.querySelector(".nav").getBoundingClientRect();
  const underNav = items.filter(x => !x.el.closest(".nav") && x.b.top < nav.bottom - 2 && x.b.bottom > 0).map(x => x.t);
  const result = ({
    width: innerWidth,
    horizontalOverflow: document.documentElement.scrollWidth - innerWidth,
    textBoxes: items.length,
    overlaps: hits.slice(0, 15),
    overlapCount: hits.length,
    underNavAtTop: underNav.slice(0, 5),
  }); console.table([result]); return result;
})();

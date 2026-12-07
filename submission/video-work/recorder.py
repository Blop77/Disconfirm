"""Full-resolution screen capture of a Playwright page via the CDP screencast.

Frames arrive only when the page repaints, each with a timestamp. `finish()` turns them into
a constant-30fps MP4 by holding each frame until the next one arrives.
"""
from __future__ import annotations

import base64
import subprocess
import time
from pathlib import Path


class Recorder:
    def __init__(self, page, out_dir: Path, width=1920, height=1080):
        self.page, self.dir = page, Path(out_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.frames: list[tuple[float, Path]] = []
        self.cdp = page.context.new_cdp_session(page)
        self.cdp.on("Page.screencastFrame", self._on_frame)
        self.w, self.h = width, height
        self.t0 = None

    def _on_frame(self, ev):
        ts = ev["metadata"].get("timestamp", time.time())
        if self.t0 is None:
            self.t0 = ts
        p = self.dir / f"f{len(self.frames):06d}.jpg"
        p.write_bytes(base64.b64decode(ev["data"]))
        self.frames.append((ts - self.t0, p))
        try:
            self.cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
        except Exception:
            pass

    def start(self):
        self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92,
                                               "maxWidth": self.w, "maxHeight": self.h, "everyNthFrame": 1})
        self.started = time.time()

    def mark(self) -> float:
        """Seconds since the first frame (for cutting)."""
        return (time.time() - self.started)

    def stop(self):
        self.cdp.send("Page.stopScreencast")
        self.stopped_after = time.time() - self.started

    def finish(self, out_mp4: Path, fps=30):
        """Hold each frame until the next; last frame held until stop()."""
        lines = []
        for i, (t, p) in enumerate(self.frames):
            nxt = self.frames[i + 1][0] if i + 1 < len(self.frames) else max(t + 0.5, self.stopped_after)
            dur = max(nxt - t, 0.001)   # real spacing; the fps filter below resamples. Clamping to 1/fps stretched time.
            lines.append(f"file '{p.name}'\nduration {dur:.4f}")
        lines.append(f"file '{self.frames[-1][1].name}'")
        (self.dir / "timestamps.txt").write_text("\n".join(f"{t:.4f} {p.name}" for t, p in self.frames) + "\n")
        (self.dir / "list.txt").write_text("\n".join(lines) + "\n")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(self.dir / "list.txt"),
                        "-vf", f"scale={self.w}:{self.h}:force_original_aspect_ratio=decrease,pad={self.w}:{self.h}:(ow-iw)/2:(oh-ih)/2:color=0x0B0B0F,fps={fps},format=yuv420p",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "16", str(out_mp4)], check=True)
        return out_mp4

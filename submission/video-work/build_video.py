"""Cut the Disconfirm demo video from the recorded takes with ffmpeg.

usage: build_video.py <app_take_dir> <site_dir> <work_dir> <out_mp4>
  app_take_dir: output of drive_app.py (app.mp4 + marks.json), recorded on a live, uncached Gemini run
  site_dir:     output of record_site.py (site.mp4 + site_marks.json)
Writes out_mp4 (H.264/AAC, 1080p, soft English subtitles) and the same name with .srt.

Each scene lasts exactly as long as its voiceover clip + PAD. Pieces of a scene are:
  play(src, a, b, speed)  footage from a to b; speed > 1 gets an on-screen "Sped up" tag
  freeze(src, t, dur)     hold the frame at t (used while the voiceover explains it; never hides a result)
Freeze points and highlight boxes are specific to the take they were picked from (see TAKE below).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
APP_DIR, SITE_DIR, WORK, OUT = (Path(a) for a in sys.argv[1:5])
WORK.mkdir(parents=True, exist_ok=True)
APP, SITE = APP_DIR / "app.mp4", SITE_DIR / "site.mp4"
M = json.loads((APP_DIR / "marks.json").read_text())
W = json.loads((SITE_DIR / "site_marks.json").read_text())
VO_TEXT = {s["id"]: s["text"] for s in json.loads((HERE.parent / "voiceover.json").read_text())}
VO_DIR = HERE / "vo"
FONT = "/System/Library/Fonts/SFNS.ttf"
PAD, VO_DELAY, FPS = 0.35, 0.12, 30
WHITE, PANEL = "0xEDEDF2", "0x15151C"


def run(cmd):
    subprocess.run(cmd, check=True)


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))


def play(src, a, b, speed=1.0, tag=None):
    return {"kind": "play", "src": src, "a": a, "b": b, "speed": speed, "tag": tag, "len": (b - a) / speed}


def freeze(src, t, d, box=None):
    return {"kind": "freeze", "src": src, "t": t, "len": d, "box": box}


# ---------------------------------------------------------------- the cut (take-specific numbers)
BOX_CP1 = (116, 846, 1688, 92)       # "Checkpoint 1. Nothing is analysed until you approve these hypotheses."
BOX_Q15 = (110, 350, 900, 86)        # Marco, line 15, "Would you pay 30 euros a month for it?" + its rewrite
BOX_OVR = (136, 716, 1420, 182)      # the link overridden in s06 (card + its radios)
BOX_IRR = (136, 236, 1420, 180)      # the same link a few seconds later in the same run, re-rendered grey "IRRELEVANT"
BOX_CP2 = (126, 596, 1660, 236)      # H3 "Checkpoint 2: your verdict" with empty verdict radios
BOX_MIND = (106, 414, 1030, 106)     # "The evidence changed the founder's mind on 2 of 3 ..." + "changed or rejected 1 ..."

s03a, s03b = M["s03_analyse_click"]
SCENES = {
    "s01": {"caption": "Your interviews already said no.",
            "pieces": lambda T: [play(SITE, W["s01"][0], W["s01"][0] + T)]},
    "s02": {"caption": "Checkpoint 1 · you approve the hypotheses",
            "pieces": lambda T: [play(APP, M["s02"][0], 8.3), freeze(APP, 8.3, T - (M["s02"][1] - M["s02"][0]), BOX_CP1),
                                 play(APP, 8.3, M["s02"][1])]},
    "s03": {"caption": "Synthetic interviews · Gemini free tier",
            "pieces": lambda T: [play(APP, M["s03"][0], s03a, 1.25, "Sped up 1.25×"),
                                 play(APP, s03a, s03b, (s03b - s03a) / (T - (s03a - M["s03"][0]) / 1.25 - (M["s03"][1] - s03b)),
                                      "Sped up {x}× · live run on Gemini's free tier"),
                                 play(APP, s03b, M["s03"][1])]},
    "s04": {"caption": "Every quote verified against its line",
            "pieces": lambda T: [play(APP, *M["s04"])]},
    "s05": {"caption": "Your own questions get checked too",
            "pieces": lambda T: [play(APP, *M["s05"]), freeze(APP, M["s05"][1] - 0.05, T - (M["s05"][1] - M["s05"][0]), BOX_Q15)]},
    "s06": {"caption": "Checkpoint 2 · you overrule the agent",
            # The re-render to grey "IRRELEVANT" landed after the driver had scrolled on, so the scene ends on the first
            # later frame of the same run where the card is back on screen (91.5 s, while H2's verdict is being filled).
            "pieces": lambda T: [play(APP, M["s06"][0], 80.8), freeze(APP, 80.8, 5.0, BOX_OVR), play(APP, 80.8, 83.0),
                                 freeze(APP, 91.5, T - (80.8 - M["s06"][0]) - 5.0 - 2.2, BOX_IRR)]},
    "s07": {"caption": "The agent has no vote",
            "pieces": lambda T: [play(APP, *M["s06b_fast"], 4.0, "H1 and H2 verdicts · sped up 4×"),
                                 play(APP, M["s07"][0], 96.9), freeze(APP, 96.9, 4.2, BOX_CP2), play(APP, 96.9, M["s07"][1])]},
    "s08": {"caption": "Evidence changed my mind: 2 of 3",
            "pieces": lambda T: [play(APP, M["s08"][0], 113.0),
                                 freeze(APP, 113.0, T - (113.0 - M["s08"][0]) - (M["s08"][1] - 113.0) / 1.25, BOX_MIND),
                                 play(APP, 113.0, M["s08"][1], 1.25, "Sped up 1.25×")]},
    "s09": {"caption": None, "tag": "In-sample results · small synthetic set",
            "lines": [(0.4, 4.7, "Gemini free tier · 8–9 calls · 17.5k–22.6k tokens · €0"),
                      (4.8, 17.4, "Evidence found 19–22/22 · Contradicting 9–11/11 · Invented quotes shown 0"),
                      (17.5, 22.6, "Ollama llama3.1:8b, offline · Contradicting 6–8/11"),
                      (22.7, 27.4, "In-sample · 5 synthetic interviews · 3 runs")],
            "pieces": lambda T: [play(SITE, W["s09"][0], W["s09"][0] + T)]},
    "s10": {"caption": "github.com/Blop77/Disconfirm",
            "pieces": lambda T: [play(SITE, W["s10"][0], W["s10"][0] + T)]},
}


# ---------------------------------------------------------------- rendering
def enc(out, vf, inputs):
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-vf", vf, "-an", "-r", str(FPS), "-c:v", "libx264", "-preset", "fast",
         "-crf", "14", "-pix_fmt", "yuv420p", str(out)])


def render_piece(p, out):
    if p["kind"] == "play":
        enc(out, f"setpts=(PTS-STARTPTS)/{p['speed']},fps={FPS}",
            ["-ss", f"{p['a']:.3f}", "-t", f"{p['b'] - p['a']:.3f}", "-i", str(p["src"])])
    else:
        enc(out, f"trim=end_frame=1,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={p['len']:.3f},fps={FPS}",
            ["-ss", f"{p['t']:.3f}", "-i", str(p["src"])])


def textfile(name, text):
    f = WORK / f"{name}.txt"
    f.write_text(text)
    return str(f)


def fade(t0, t1, k=0.3):
    return f"if(lt(t,{t0}),0,if(lt(t,{t0 + k}),(t-{t0})/{k},if(lt(t,{t1 - k}),1,if(lt(t,{t1}),({t1}-t)/{k},0))))"


def pill(name, text, t0, t1, size=40, y="h-150"):
    return (f"drawtext=fontfile={FONT}:textfile='{textfile(name, text)}':fontsize={size}:fontcolor={WHITE}:"
            f"box=1:boxcolor={PANEL}@0.94:boxborderw=24|30:x=78:y={y}:alpha='{fade(t0, t1)}'")


def tag(name, text, t0, t1, y=46):
    return (f"drawtext=fontfile={FONT}:textfile='{textfile(name, text)}':fontsize=30:fontcolor={WHITE}:"
            f"box=1:boxcolor={PANEL}@0.94:boxborderw=16|22:x=w-tw-70:y={y}:enable='between(t,{t0:.3f},{t1:.3f})'")


def box(b, t0, t1):
    x, y, w, h = b
    return f"drawbox=x={x}:y={y}:w={w}:h={h}:color={WHITE}@0.9:t=4:enable='between(t,{t0 + 0.25:.3f},{t1:.3f})'"


def build_scene(sid, cfg):
    vo = VO_DIR / f"{sid}.mp3"
    T = round(dur(vo) + PAD, 3)
    pieces = cfg["pieces"](T)
    files, overlays, t = [], [], 0.0
    for i, p in enumerate(pieces):
        f = WORK / f"{sid}_p{i}.mp4"
        render_piece(p, f)
        files.append(f)
        if p["kind"] == "play" and p["speed"] > 1.01 and p.get("tag"):
            overlays.append(tag(f"{sid}_tag{i}", p["tag"].replace("{x}", f"{p['speed']:.0f}"), t, t + p["len"]))
        if p["kind"] == "freeze" and p.get("box"):
            overlays.append(box(p["box"], t, t + p["len"]))
        t += p["len"]
    (WORK / f"{sid}_list.txt").write_text("".join(f"file '{f.name}'\n" for f in files))
    raw = WORK / f"{sid}_raw.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(WORK / f"{sid}_list.txt"), "-c", "copy", str(raw)])
    if cfg.get("caption"):
        overlays.append(pill(f"{sid}_cap", cfg["caption"], 0.4, min(5.6, T - 0.3)))
    if cfg.get("tag"):
        overlays.append(tag(f"{sid}_scenetag", cfg["tag"], 0.0, T, y=130))  # below the site's nav bar
    for j, (a, b, text) in enumerate(cfg.get("lines", [])):
        overlays.append(pill(f"{sid}_line{j}", text, a, b, size=38))
    vf = ",".join([f"tpad=stop_mode=clone:stop_duration=10", f"trim=duration={T}", "setpts=PTS-STARTPTS", *overlays, "format=yuv420p"])
    script = WORK / f"{sid}_filter.txt"
    script.write_text(f"[0:v]{vf}[v];[1:a]adelay={int(VO_DELAY * 1000)}:all=1,apad,atrim=0:{T},aresample=48000,"
                      f"aformat=channel_layouts=stereo[a]")
    out = WORK / f"{sid}.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-i", str(vo), "-/filter_complex", str(script), "-map", "[v]", "-map", "[a]",
         "-r", str(FPS), "-c:v", "libx264", "-preset", "fast", "-crf", "14", "-c:a", "aac", "-b:a", "192k", str(out)])
    print(f"{sid}: {T:.2f}s, pieces {[round(p['len'], 2) for p in pieces]} (sum {sum(p['len'] for p in pieces):.2f})")
    return out, T


def end_card(T=4.5):
    lines = [("Disconfirm", 96, 300), ("github.com/Blop77/Disconfirm", 52, 470), ("blop77.github.io/Disconfirm", 52, 550),
             ("Sample interviews are synthetic, written by our team. Evaluation numbers are in-sample.", 30, 740),
             ("Voiceover: AI voice by ElevenLabs", 30, 800)]
    dt = [f"drawtext=fontfile={FONT}:textfile='{textfile(f'end{i}', s)}':fontsize={size}:"
          f"fontcolor={WHITE if size > 40 else '0x9A9AA8'}:x=(w-tw)/2:y={y}:alpha='{fade(0.2, T + 1, 0.5)}'"
          for i, (s, size, y) in enumerate(lines)]
    script = WORK / "end_filter.txt"
    script.write_text(f"color=c=0x0B0B0F:s=1920x1080:r={FPS}:d={T},{','.join(dt)},format=yuv420p[v];"
                      f"anullsrc=r=48000:cl=stereo,atrim=0:{T}[a]")
    out = WORK / "end.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-/filter_complex", str(script), "-map", "[v]", "-map", "[a]", "-c:v", "libx264",
         "-preset", "fast", "-crf", "14", "-c:a", "aac", "-b:a", "192k", str(out)])
    return out, T


# ---------------------------------------------------------------- subtitles
def chunks(text, limit=64):
    text = re.sub(r"\bH three\b", "H3", text)
    out = []
    for sent in re.split(r"(?<=[.?!])\s+", text.strip()):
        while len(sent) > limit:
            cut = max((m.end() for m in re.finditer(r"[,:]\s", sent[:limit + 1])), default=0)
            if cut < 20:
                cut = sent.rfind(" ", 0, limit) + 1
            out.append(sent[:cut].strip()); sent = sent[cut:].strip()
        if sent:
            out.append(sent)
    return out


def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def build_srt(starts):
    cues = []
    for sid, start in starts:
        d = dur(VO_DIR / f"{sid}.mp3")
        parts = chunks(VO_TEXT[sid])
        total = sum(len(p) for p in parts)
        t = start + VO_DELAY
        for p in parts:
            span = d * len(p) / total
            cues.append((t, t + span - 0.05, p)); t += span
    return "".join(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{txt}\n\n" for i, (a, b, txt) in enumerate(cues, 1))


def main():
    clips, starts, t = [], [], 0.0
    for sid, cfg in SCENES.items():
        out, T = build_scene(sid, cfg)
        clips.append(out); starts.append((sid, t)); t += T
    end, Te = end_card()
    clips.append(end); t += Te
    srt = OUT.with_suffix(".srt")
    srt.write_text(build_srt(starts))
    n = len(clips)
    fc = "".join(f"[{i}:v][{i}:a]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
    tmp = WORK / "joined.mp4"
    run(["ffmpeg", "-v", "error", "-y", *sum((["-i", str(c)] for c in clips), []), "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
         "-r", str(FPS), "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-ar", "48000", str(tmp)])
    run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-i", str(srt), "-map", "0", "-map", "1", "-c:v", "copy", "-c:a", "copy",
         "-c:s", "mov_text", "-metadata:s:s:0", "language=eng", "-metadata:s:s:0", "title=English",
         "-metadata", "title=Disconfirm demo", "-movflags", "+faststart", str(OUT)])
    print(json.dumps({"total_s": round(t, 2), "scene_starts": {s: round(a, 2) for s, a in starts}, "out": str(OUT), "srt": str(srt)}))


if __name__ == "__main__":
    main()

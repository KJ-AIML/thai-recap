"""Render a recap from a hand-written script (verified facts, chosen shots) instead of the auto Gemini script.

Scripts should follow SCRIPT_RULES.md: scene-by-scene, chronological, with short connecting beats;
no fixed duration cap (length follows the story); ~3 s hard cuts; hook and cliffhanger.

usage: python tools/recap_from_script.py script.json OUT_DIR [--layout ref] [--group 8]

script.json:
{ "title": "...", "title2": "...", "sources": {"T": "/path/trailer.mp4", ...},
  "bgm": "assets/music/bed_tense.mp3", "bgm_level": 0.10,
  "lines": [ {"text": "Thai narration", "shots": [["T", 13.2, 14.6], ["R", 0.0, 6.1, 0.2]]}, ... ] }
Each shot is [source_alias, start_s, end_s, optional x_bias(-0.5..0.5)]. A line's narration time is shared across its
shots in proportion to their length (hard cuts). TTS: Gemini only (RECAP_TTS_* env / defaults), batched in groups of
--group lines (one request per group). If a batch can't be split it falls back to per-line Gemini, never Edge.
"""
import sys, json, os, argparse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from recap import tts, subs, render
from recap.util import Progress, probe_duration
from recap.config import ROOT

def voice_lines(lines, workdir: Path, prog, group=8, gender="male", speed=1.0):
    for g0 in range(0, len(lines), group):
        grp = lines[g0:g0 + group]
        gw = workdir / f"g{g0:03d}"; gw.mkdir(parents=True, exist_ok=True)
        ok = tts.synthesize_batch(grp, gender, speed, gw, prog) if len(grp) > 1 else None
        if ok:
            continue
        prog(45, f"batch {g0} failed -> per-line Gemini")
        for i, ln in enumerate(grp):
            raw = gw / f"single_{i:02d}.wav"
            if not raw.exists():
                tts._gemini(ln["text"], tts.VOICES["gemini"][gender], raw, timeout=120)
            out = gw / f"line_{i:02d}.wav"
            ln["dur"] = tts._post(raw, out, speed); ln["audio"] = str(out); ln["tts"] = "gemini"; ln["raw"] = str(raw)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script"); ap.add_argument("out_dir")
    ap.add_argument("--layout", default="ref"); ap.add_argument("--group", type=int, default=8)
    ap.add_argument("--name", default="recap")
    a = ap.parse_args()
    sc = json.load(open(a.script, encoding="utf-8"))
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    work = out / "work"; work.mkdir(exist_ok=True)
    prog = Progress()
    lines = [dict(text=l["text"], emphasis=l.get("emphasis", False),
                  shots=[{"src": sc["sources"][s[0]], "start": s[1], "end": s[2], "x": (s[3] if len(s) > 3 else 0.0)}
                         for s in l["shots"]]) for l in sc["lines"]]
    voice_lines(lines, work / "tts", prog, a.group)
    total = render.plan(lines, 0)
    ass = subs.build_ass(lines, "9:16", total, sc.get("title", ""), sc.get("title2", ""), sc.get("credit", ""),
                         layout=a.layout)
    bgm = sc.get("bgm"); bgm = (ROOT / bgm) if bgm and not os.path.isabs(bgm) else bgm
    mp4 = out / f"{a.name}.mp4"
    dur = render.render(lines, None, "9:16", ass, work, mp4, prog, bgm=bgm, bgm_level=sc.get("bgm_level", 0.10),
                        layout=a.layout)
    json.dump({"duration": dur, "lines": [{k: l.get(k) for k in ("text", "t0", "dur", "seg_dur")} for l in lines]},
              open(out / f"{a.name}_timeline.json", "w"), ensure_ascii=False, indent=1)
    prog(100, f"done {dur:.1f}s -> {mp4}")

if __name__ == "__main__":
    main()

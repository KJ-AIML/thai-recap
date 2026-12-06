import argparse, json
from .pipeline import Options, run

def main():
    ap = argparse.ArgumentParser(description="Thai recap clip generator / สร้างคลิปเล่าเรื่องพากย์ไทย")
    ap.add_argument("src", help="video URL or local file")
    ap.add_argument("--length", type=int, default=0,
                    help="soft duration hint in seconds; 0 = length follows the story, no cap")
    ap.add_argument("--gender", choices=["male", "female"], default="male")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--layout", choices=["classic", "ref"], default="classic",
                    help="ref = black canvas, fixed 2-line title, footage band, hard cuts, no zoom (9:16 only)")
    ap.add_argument("--tts-model", default="", help="Gemini TTS model (default gemini-3.8-flash-tts)")
    ap.add_argument("--voice", default="", help="Gemini voice id, e.g. th-th-storyteller-1, Charon, Kore")
    ap.add_argument("--narrator", default="", help="narrator preset: storyteller | suspense | lively")
    ap.add_argument("--style", default="", help="free-text narrator direction (overrides --narrator)")
    ap.add_argument("--aspect", choices=["9:16", "16:9", "both"], default="9:16")
    ap.add_argument("--visual", choices=["video", "mixed", "image"], default="mixed")
    ap.add_argument("--tts", choices=["gemini", "edge", "elevenlabs", "google"], default="gemini")
    ap.add_argument("--bgm", default="auto", help="auto | none | path")
    ap.add_argument("--bgm-level", type=float, default=0.16)
    ap.add_argument("--credit", default="")
    ap.add_argument("--name", default="")
    ap.add_argument("--brief-file", default="", help="text file with an extra creative brief / allowed facts")
    a = ap.parse_args()
    import os
    for flag, env in (("tts_model", "RECAP_TTS_MODEL"), ("voice", "RECAP_TTS_VOICE"),
                      ("narrator", "RECAP_TTS_NARRATOR"), ("style", "RECAP_TTS_STYLE")):
        if getattr(a, flag):
            os.environ[env] = getattr(a, flag)
    r = run(Options(src=a.src, length=a.length, gender=a.gender, speed=a.speed, aspect=a.aspect, visual=a.visual,
                    tts=a.tts, bgm=a.bgm, bgm_level=a.bgm_level, credit=a.credit, name=a.name,
                    layout=a.layout, brief=open(a.brief_file, encoding="utf-8").read() if a.brief_file else ""))
    r.pop("log", None)
    print(json.dumps({k: r[k] for k in ("videos", "thumbnails", "duration", "tts_provider", "voice", "analysis_model",
                                        "cost_usd_paid_tier_est", "cost_thb_est", "elapsed_s")}, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()

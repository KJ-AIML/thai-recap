# Thai Recap — วางลิงก์ ได้คลิปเล่าเรื่องพากย์ไทย

เครื่องมือรันบนเครื่องตัวเอง (http://127.0.0.1:8000) วางลิงก์วิดีโอหรืออัปโหลดไฟล์ → Gemini ดูคลิปทั้งเรื่องแล้วแบ่งฉาก →
เขียนบทพากย์ไทยสไตล์ช่อง "เล่าหนัง" (เปิดด้วย hook, เล่าทีละฉากตามลำดับเหตุการณ์ มีช่วงเชื่อมระหว่างฉาก, ภาษาพูด ความยาวตามเรื่อง) → พากย์ไทยทีละบรรทัด → ตัดภาพให้พอดีเสียง
(ตัด / สโลว์ / ฟรีซ / ซูมช้า / Ken Burns) → ซับไทยตัวใหญ่ (Kanit, ตัดคำด้วย PyThaiNLP, ไฮไลต์คำสำคัญสีเหลือง) →
ได้ MP4 แนวตั้ง 9:16 และ/หรือ 16:9 + ภาพปกพร้อมชื่อเรื่องภาษาไทย + แคปชัน/แฮชแท็ก

A local "paste a video URL → get a Thai‑narrated recap short" tool. Clean MIT-compatible pipeline (no AGPL code);
ideas borrowed from NarratoAI / MoneyPrinterTurbo.

## Pipeline
| Step | Tech |
|---|---|
| Download | `yt-dlp` (≤720p, prefers H.264) or direct .mp4 URL / upload → normalized H.264 master + 360p proxy |
| Understand | Gemini File API, JSON scene list with timestamps, dramatic score, story beat, best thumbnail time. Model chain: `gemini-3.1-pro-preview` → `gemini-3.8-flash` → `gemini-3.5-flash` → `gemini-3-flash-preview` → `gemini-2.5-pro` (unavailable/timeout models are skipped for 1 h) |
| Script | Same chain, text-only call on the scene list → Thai lines narrated scene by scene in chronological order, with short connecting beats (what happens, who meets whom, why it leads to the next scene). No fixed duration or word budget; length follows the story. Lines include `src_start/src_end` (~3 s hard cuts), `visual` (video/still), `emphasis`, `keyword`, cover title, caption, hashtags. See `SCRIPT_RULES.md`. |
| Voice | Gemini TTS `gemini-3.8-flash-tts` (default; male `th-th-storyteller-1` native Thai voice, female *Kore*; verbatim text + `speechMetadata.style` narrator preset) · Edge TTS (free fallback, Niwat/Premwadee) · ElevenLabs `eleven_v3` · Google Cloud Chirp3-HD. Per-line synthesis (cached), silence trimmed, tempo via `atempo`. Narration is not sped up to hit a duration cap; length follows the story |
| Edit | ffmpeg per segment: blur-fill reframe, 2× upscale + `zoompan` slow zoom / punch-zoom on emphasis, slow-mo or freeze to fit narration, Ken Burns on stills |
| Audio | narration loudnorm −14 LUFS, optional BGM ducked with `sidechaincompress` |
| Subs | PyThaiNLP `newmm` chunks (≤15 visible chars on 9:16), `.ass` with Kanit ExtraBold, pop-in, yellow keyword, title band on 9:16, credit line |
| Thumbnail | Gemini's dramatic frame (sanity-scored vs top dramatic scenes) + Pillow/raqm Thai title |
| Cost | token/char accounting per call → `output/<job>.json` (`cost_usd_paid_tier_est`) |

## Setup / ติดตั้ง
```bash
cd /workspace/thai-recap
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # needs ffmpeg (with libass) + yt-dlp
export GEMINI_API_KEY=...            # or GEMINI_TTS_API_KEY_2
export ELEVENLABS_API_KEY=...        # optional
export GOOGLE_TTS_API_KEY=...        # optional (Cloud Text-to-Speech API enabled)
./tools/make_bgm.sh                  # optional: generate an original music bed into assets/music/
```

## Run / ใช้งาน
Web UI:
```bash
.venv/bin/uvicorn recap.web:app --host 127.0.0.1 --port 8000
# เปิด http://127.0.0.1:8000
```
CLI:
```bash
.venv/bin/python -m recap.cli "https://www.youtube.com/watch?v=_cMxraX_5RE" \
  --aspect both --gender male --speed 1.0 --visual mixed --tts gemini \
  --credit "ภาพ: Sprite Fright © Blender Foundation (CC BY 4.0)"
```
Options: `--length` optional soft duration hint in seconds (`0` or omit = length follows the story; never a hard cap, and narration is not sped up to fit) · `--gender male|female` · `--speed 0.8–1.5` (default 1.0) · `--aspect 9:16|16:9|both` ·
`--visual video|mixed|image` · `--tts gemini|edge|elevenlabs|google` · `--bgm auto|none|file` · `--bgm-level 0.16`

Outputs go to `output/`: `<job>_9x16.mp4`, `<job>_16x9.mp4`, `<job>_thumb_*.jpg`, `<job>_script.txt`, `<job>.json`.
Everything is cached in `work/` (download, analysis, script, TTS) so re-renders are fast and cost nothing extra.

## Script rules (Dec 2026)
See `SCRIPT_RULES.md`. In short: narrate scene by scene in chronological order, with a short connecting beat between events.
Do not jump from event 1 to 10 to 20. Do not compress the story to hit a time or word budget — longer is fine.
Keep a hook at the start, a cliffhanger or closing beat at the end, and ~3 s hard cuts when selecting footage.

## ข้อควรระวัง / Caveats
- ใช้กับคลิปที่มีสิทธิ์เท่านั้น (คลิปของตัวเอง, Creative Commons, public domain). การ์ตูน/หนังมีลิขสิทธิ์จะโดน Content ID และไม่ได้เงิน
- CC‑BY sources need attribution → use `--credit`.
- Free-tier Gemini keys have 0 quota for Pro models → the tool falls back to Flash automatically. Enable billing for Pro.
- Edge TTS is an unofficial endpoint — fine for testing, use Gemini/ElevenLabs/Azure for anything commercial.

## Voice config (30 Nov 2026)
`--tts-model` (default `gemini-3.8-flash-tts`) · `--voice` (e.g. `th-th-storyteller-1`, `Kore`, `Algenib`, `Charon`) ·
`--narrator storyteller|suspense|lively` · `--style "<free text direction>"` · `--speed` now defaults to 1.0 (natural pace).
Same as env `RECAP_TTS_MODEL`, `RECAP_TTS_VOICE[_MALE|_FEMALE]`, `RECAP_TTS_NARRATOR`, `RECAP_TTS_STYLE`.
Gemini 3.8 TTS reads `text` verbatim, so the direction goes in `speechMetadata.style` (that is why it used to read the English prompt aloud).
Thai voices from the Extended Voice Library: `GET /v1beta/voices?languageCode=th-TH` → `th-th-storyteller-1` (male, Bangkok), `th-th-podcaster-1` (female, husky).
Paid key: `GEMINI_API_KEY_BILLED` is used before the default key file. Tier 1 limit = 100 TTS requests/day per model, so prefer `RECAP_TTS_BATCH=1` for long scripts.

## TTS notes (tested 26 Oct 2026)
| Provider | Result | Notes |
|---|---|---|
| Gemini `gemini-3.1-flash-tts-preview` (Charon/Kore) | **Best**: exact transcript, fluent, fewest pauses, takes a style prompt | **Free tier = 10 requests/day/model** → per-line mode only covers ~10 lines/day. Enable billing, or try `RECAP_TTS_BATCH=1` (whole script in 1 request, split on pauses; experimental) |
| Gemini `gemini-3.8-flash-tts` | Rejected | read the English style prompt aloud / very slow with long pauses |
| Gemini `gemini-3.8-flash-lite-tts` | Rejected | dropped whole lines in a 3-line test, misread tone marks |
| ElevenLabs `eleven_v3` (`language_code=th`) | Good, natural | `eleven_multilingual_v2` rejects Thai. Free plan has ~1k chars left = not enough for a typical recap script |
| Edge TTS Niwat / Premwadee | Good, exact transcript, free | unofficial endpoint; Premwadee/Achara intermittently return *NoAudioReceived*, so rate is fixed at +0% and speed is applied with `atempo` |
| Google Cloud Chirp3-HD | not tested | `GOOGLE_TTS_API_KEY` currently rejected as invalid |

Fallback logic: the primary provider is probed on the first uncached line; if its daily quota is gone the whole script goes to
one fallback (ElevenLabs if enough credits → Google → Edge) so the narrator stays one voice. Per-line fallback is used only
when ≤25 % of lines fail (`max_mixed`).

## Long form (8-12 min "สปอยล์หนัง") / คลิปยาว
- Long-form path (chunked analysis + part-by-part script) kicks in when the source is analysed in chunks, is ~20+ minutes, or `--length` is 240+. Sources longer than ~33 min (`RECAP_CHUNK_SEC`, default 1500 s) are analysed in
  chunks (360p proxy, LOW media resolution, cached per chunk). If a chunk result is incomplete or loops (weak fallback model),
  that chunk is redone as 4 shorter pieces automatically.
- The script is written **part by part** (one Gemini call per chunk, cached per part) with chapters (hook → acts → ending);
  16:9 shows a red chapter tag at each chapter start. Reused footage windows are moved to unused shots (`dedupe_visuals`),
  and Ken Burns moves rotate (zoom in / pan left / pan right / zoom out).
- `tools/build_compilation.py clips_dir out.mp4` joins several official clips (named `NN_<id>.mp4` in story order) into one
  story master and drops repeated footage it can fingerprint (2 fps dHash, letterbox-normalised).
- `tools/check_narration.py video.mp4 30 240` transcribes 30 s starting at 240 s for a spot check.
- Useful env: `RECAP_LLM_ATTEMPTS` (retries per model on 503), `RECAP_LLM_TIMEOUT`, `RECAP_MODELS`, `RECAP_LONG_ONECALL=1`.

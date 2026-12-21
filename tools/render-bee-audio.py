#!/usr/bin/env python3
"""Render Bee Prep word clips with Kokoro (see render-spelling-audio.py for the why).

The word data lives OUTSIDE this public repo, so its path is an argument:

  ~/theLab/kokoro-venv/bin/python tools/render-bee-audio.py <bee.json> [--pron pron.json] [--only id,id] [--force]

  audio/bee/<id>.m4a     the word
  audio/bee/<id>.d.m4a   word + definition, only for words with a sound-alike ("h")

Clips are named by id, not by word, so capitals, accents, hyphens and spaces
can't collide and file names don't spell out the list. pron.json maps a word to
Kokoro phonemes for the ones its dictionary gets wrong; a changed override
needs --only <id> --force (and a BEE_AUDIO bump in sw.js if already shipped).
"""
import argparse, json, os, subprocess, sys, tempfile
import numpy as np, soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "audio", "bee")
SR = 24000

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data"); ap.add_argument("--pron"); ap.add_argument("--only")
    ap.add_argument("--voice", default="af_heart"); ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    words = json.load(open(a.data, encoding="utf-8"))["words"]
    pron = json.load(open(a.pron, encoding="utf-8")) if a.pron else {}
    only = {int(x) for x in a.only.split(",")} if a.only else None
    def mark(w):
        return "[%s](/%s/)" % (w, pron[w]) if w in pron else w
    jobs = []
    for w in words:
        if only and w["id"] not in only: continue
        jobs.append((mark(w["w"]) + ".", 0.9, os.path.join(OUT, "%d.m4a" % w["id"])))
        if w.get("h"):
            jobs.append((mark(w["w"]) + ". " + w["d"].rstrip(".") + ".", 0.9, os.path.join(OUT, "%d.d.m4a" % w["id"])))
    todo = [j for j in jobs if a.force or not os.path.exists(j[2])]
    print(f"{len(jobs)} clips, {len(todo)} to render with {a.voice}")
    if not todo: return
    from kokoro import KPipeline
    pipe = KPipeline(lang_code=a.voice[0], repo_id="hexgrad/Kokoro-82M")
    os.makedirs(OUT, exist_ok=True)
    for i, (text, speed, path) in enumerate(todo, 1):
        clip = np.concatenate([np.asarray(x) for _, _, x in pipe(text, voice=a.voice, speed=speed)]).astype(np.float32)
        clip = clip / (np.abs(clip).max() or 1.0) * 0.89
        pad = np.zeros(int(SR * 0.05), dtype=np.float32)
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp: wav = tmp.name
        try:
            sf.write(wav, np.concatenate([pad, clip, pad]), SR)
            subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "32000", wav, path], check=True)
        finally:
            os.unlink(wav)
        if i % 50 == 0 or i == len(todo): print(f"  [{i}/{len(todo)}]", flush=True)

if __name__ == "__main__":
    main()

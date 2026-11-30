#!/usr/bin/env python3
"""Pre-render chapel-lines.html clips with Kokoro (free, local TTS) -> audio/chapel/<id>.m4a.

Same pipeline as render-spelling-audio.py (af_heart, AAC via afconvert, played
through <audio> so the iPhone silent switch doesn't mute it).

CLIPS below holds the *spoken* text. It can differ from what's displayed in
chapel-lines.html: names are respelled with Kokoro's inline phoneme markup,
[word](/phonemes/).
Clip ids must match the `clip` fields in chapel-lines.html.

Run with the Kokoro venv (Python 3.12):
  ~/theLab/kokoro-venv/bin/python tools/render-chapel-audio.py
  ~/theLab/kokoro-venv/bin/python tools/render-chapel-audio.py --force --only a1-line
  ~/theLab/kokoro-venv/bin/python tools/render-chapel-audio.py --phonemes   # print, don't render
Unlike the spelling script, this one never writes audio/VOICE.
"""
import argparse, os, subprocess, tempfile
import numpy as np, soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "audio", "chapel")
SR = 24000

# Respellings (checked against Kokoro's phoneme output)
JUAN = "Juan"  # Kokoro default, "hwahn"
DE_COLORES = "[De Colores](/dA kOlˈɔɹɛs/)"  # default says "duh KULLers"

# id: (text, voice, speed)
CLIPS = {
    # Skit, "Our Lady of Guadalupe"
    "skit-cue": (f"Good {JUAN} would be there to help at Mass, as was his will to do. "
                 "When suddenly before him stood, a Lady dressed in blue.", "af_heart", 0.92),
    "skit-line": ("The Lady asked him kindly, would he the Bishop tell, "
                  "that here a temple must be built. This deed would please her well.", "af_heart", 0.88),
    "skit-next": (f"In haste, good {JUAN} walked down the hill, and gave the message clear. "
                  "Alas! The Bishop would not believe the words that he would hear.", "af_heart", 0.92),
    # Announcement 1
    "a1-cue": ("The choir finishes singing Silent Night. The piano stops.", "af_heart", 1.0),
    "a1-line": ("Please stand to recite the Hail Mary in Spanish, which is on your program sheet, "
                "led by Aurora Hannum.", "af_heart", 0.92),
    # Announcement 2
    "a2-cue": ("Everyone prays the Hail Mary in Spanish. It ends like this.", "af_heart", 1.0),
    "a2-es": ("Santa María, Madre de Dios, ruega por nosotros pecadores, "
              "ahora y en la hora de nuestra muerte. Amén.", "ef_dora", 0.9),
    "a2-line": ("Please be seated. Joey Goldstein and Emily Southern will now read our Thank Yous.", "af_heart", 0.92),
    # Announcement 3
    "a3-cue": ("Joey and Emily finish reading the Thank Yous.", "af_heart", 1.0),
    "a3-line": (f"Please stand. Our closing song is {DE_COLORES}. Please refer to your program sheet.",
                "af_heart", 0.92),
    # Shared
    "your-turn": ("Your turn!", "af_heart", 1.0),
}

class Voices:
    def __init__(self):
        self.pipes = {}

    def pipe(self, voice):
        lang = voice[0]  # a = American English, e = Spanish
        if lang not in self.pipes:
            from kokoro import KPipeline
            self.pipes[lang] = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
        return self.pipes[lang]

    def phonemes(self, text, voice):
        return " | ".join(ps for _, ps, _ in self.pipe(voice)(text, voice=voice))

    def render(self, text, voice, speed, path):
        chunks = [np.asarray(a) for _, _, a in self.pipe(voice)(text, voice=voice, speed=speed)]
        clip = np.concatenate(chunks).astype(np.float32)
        clip = clip / (np.abs(clip).max() or 1.0) * 0.89
        pad = np.zeros(int(SR * 0.05), dtype=np.float32)
        clip = np.concatenate([pad, clip, pad])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            wav = tmp.name
        try:
            sf.write(wav, clip, SR)
            subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "32000", wav, path], check=True)
        finally:
            os.unlink(wav)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="re-render clips that already exist")
    ap.add_argument("--only", help="comma-separated clip ids")
    ap.add_argument("--phonemes", action="store_true", help="print phonemes instead of rendering")
    args = ap.parse_args()
    ids = args.only.split(",") if args.only else list(CLIPS)
    v = Voices()
    if args.phonemes:
        for i in ids:
            text, voice, _ = CLIPS[i]
            print(f"{i} [{voice}]: {v.phonemes(text, voice)}")
        return
    todo = [i for i in ids if args.force or not os.path.exists(os.path.join(OUT, i + ".m4a"))]
    print(f"{len(ids)} clips, {len(todo)} to render")
    for n, i in enumerate(todo, 1):
        text, voice, speed = CLIPS[i]
        v.render(text, voice, speed, os.path.join(OUT, i + ".m4a"))
        print(f"  [{n}/{len(todo)}] audio/chapel/{i}.m4a")

if __name__ == "__main__":
    main()

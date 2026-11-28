"""Turn the narration lines in video/narration.txt (one scene per paragraph) into audio files with durations.

    python video/narrate.py video/narration.txt video/out/voice

Uses edge-tts (pip install edge-tts). Prints each scene's length so the footage can be cut to fit.
"""

from __future__ import annotations

import asyncio
import subprocess
import sys
from pathlib import Path

import edge_tts

VOICE = "en-GB-RyanNeural"
RATE = "+4%"


def duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    return float(out.strip())


async def main(script: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = [p.strip() for p in script.read_text(encoding="utf-8").split("\n\n") if p.strip()]
    total = 0.0
    for i, text in enumerate(scenes, 1):
        path = out_dir / f"scene_{i:02d}.mp3"
        await edge_tts.Communicate(" ".join(text.split()), VOICE, rate=RATE).save(str(path))
        d = duration(path)
        total += d
        print(f"scene {i:02d}: {d:5.1f} s  {text[:70]}")
    print(f"total narration: {total:.1f} s")


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]), Path(sys.argv[2])))

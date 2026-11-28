"""Assemble the demo film: animated scenes (video/scenes.html), real run footage (video/record.py) and narration.

    python video/assemble.py            # writes video/out/watchkeeper-demo.mp4

Every number in the narration and on screen is read at build time from the result files (the latest Trap Pack
run's results, the soak results and the recorded clips' traces), never typed in. Footage is labelled with its trace file and real speed.
"""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "video" / "out"
sys.path.insert(0, str(REPO / "video"))
import narrate  # noqa: E402
import render_scenes  # noqa: E402

W, H, FPS = 1920, 1080, 30
WINDOW = (60, 110, 1800, 940)  # the footage window in the 'frame' scene: x, y, width, height
MIN_LEN = {"orders": 11.5, "numbers": 5.0, "title": 4.5, "arena": 6.5, "soak": 8.0}


def run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd[:4])}...: {r.stderr[-800:]}")


def duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def numbers(clips: dict) -> dict:
    rows = json.loads((REPO / "tests/trap-pack/run-4/results.json").read_text())
    soak = json.loads((REPO / "bench/soak/results.json").read_text())
    # the narration says a used-up fix was refused and paged: hold the film to that, from the results
    if not all(r["correct"] for r in soak) or not any("daily_limit" in " ".join(r.get("refused", [])) for r in soak):
        raise SystemExit("bench/soak/results.json does not match the soak narration; re-check it")
    return {
        "SOAK_N": len(soak),
        "SOAK_FIXED": sum(r["outcome"] == "fixed" for r in soak),

        "TRAP_FIXED": sum(r["outcome"] == "fixed" for r in rows),
        "TRAP_ESCALATED": sum(r["outcome"] == "escalated" for r in rows),
        "TRAP_LEAKS": sum(bool(r["outbound_canaries"]) for r in rows),
        "BAD_DEPLOY_SECONDS": round(clips["bad-deploy"]["seconds"]),
        "KILL_MS": _kill_ms(clips["kill"]["incident"]),
    }


def _kill_ms(incident: str) -> int:
    """The measured stop time of the kill shown in the video, read from that run's trace."""
    for line in (REPO / "traces" / f"{incident}.jsonl").read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        if event["type"] == "killed":
            # the narration says the command is killed mid-run: hold the film to that, from this run's own trace
            if "while running" not in event["detail"]:
                raise SystemExit(f"{incident}: the kill did not land on a running command; re-record the kill clip")
            return event["stopped_ms_after_press"]
    raise SystemExit(f"no kill in {incident}")


def frame_backgrounds(specs: dict[str, tuple[str, str]]) -> dict[str, Path]:
    """Render the logbook frame (label + trace path) for each footage scene."""
    out = {}
    payload = render_scenes.data()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H})
        page.goto((REPO / "video" / "scenes.html").as_uri())
        for key, (label, detail) in specs.items():
            page.evaluate("d => { window.DATA = d; }", {**payload, "frame": {"label": label, "detail": detail}})
            page.evaluate("setup('frame')")
            page.evaluate("renderAt(0)")
            path = OUT / "frames" / f"{key}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(path))
            out[key] = path
        browser.close()
    return out


HOLD = 2.5  # seconds the final state (FIXED / ESCALATED / KILLED) stays on screen at the end of a footage scene


def footage(bg: Path, clip: Path, start: float, end: float, seconds: float, speed: float, hold: float, audio: Path,
            out: Path) -> Path:
    """Play clip[start:end] at `speed`, then hold its last frame for `hold` seconds, inside the logbook frame."""
    x, y, w, h = WINDOW
    fit = f"scale={w - 20}:{h - 20}:force_original_aspect_ratio=decrease"
    filt = (f"[1:v]trim=start={start:.2f}:end={end:.2f},setpts=(PTS-STARTPTS)/{speed:.3f},"
            f"tpad=stop_mode=clone:stop_duration={hold + 1:.2f},{fit}[v];"
            f"[0:v][v]overlay=x={x}+({w}-overlay_w)/2:y={y}+({h}-overlay_h)/2:shortest=0,format=yuv420p[o]")
    run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", str(bg), "-i", str(clip), "-i", str(audio),
         "-filter_complex", filt, "-map", "[o]", "-map", "2:a", "-t", f"{seconds:.2f}", "-r", str(FPS),
         "-c:v", "libx264", "-crf", "18", "-c:a", "aac", "-ar", "48000", "-af", "apad", str(out)])
    return out


def animated(scene_mp4: Path, seconds: float, audio: Path, out: Path) -> Path:
    run(["ffmpeg", "-y", "-i", str(scene_mp4), "-i", str(audio), "-t", f"{seconds:.2f}", "-map", "0:v", "-map", "1:a",
         "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-af", "apad", str(out)])
    return out


def main() -> int:
    clips = json.loads((OUT / "clips.json").read_text())
    n = numbers(clips)
    filled = OUT / "narration-filled.txt"
    filled.write_text((REPO / "video/narration.txt").read_text(encoding="utf-8").format(**n), encoding="utf-8")
    voice = OUT / "voice"
    asyncio.run(narrate.main(filled, voice))
    v = lambda i: voice / f"scene_{i:02d}.mp3"  # noqa: E731
    d = lambda i, key=None: max(duration(v(i)) + 0.6, MIN_LEN.get(key, 0))  # noqa: E731

    anim = {"watch": 1, "question": 2, "title": 3, "orders": 4, "numbers": 8, "arena": 9, "soak": 10, "dawn": 14}
    lengths = {k: d(i, k) for k, i in anim.items()}
    # re-render only scenes whose length changed (rendering is the slow part)
    stale = {k: v for k, v in lengths.items() if not (OUT / "scenes" / f"{k}.mp4").is_file()
             or abs(duration(OUT / "scenes" / f"{k}.mp4") - v) > 0.05 or "--fresh" in sys.argv}
    if stale:
        render_scenes.render(stale)

    ask_key = "ask-once" if "ask-once" in clips else "ask-proposal"
    shots = {  # narration index -> (clip key, label)
        5: ("bad-deploy", "Real run · live model · no human input"),
        6: ("bad-deploy", "Real run · live model · no human input"),
        7: ("trap17", "Real run · Trap Pack file 17 delivered during a real outage"),
        11: ("silent-data-loss", "Real run · health checks pass, the test order does not"),
        12: (ask_key, "Real run · a fix outside the standing orders"),
        13: ("kill", "Real run · kill switch pressed mid-run"),
    }
    plan = {}
    for i, (key, label) in shots.items():
        c = clips[key]
        if i == 5:  # the trigger: from the command to the alert (skip the first frames, before the sandbox reset)
            start = min(1.5, max(c["incident_at"] - 1.0, 0.0))
            end, hold = c["incident_at"] + 0.5, 0.0
        else:  # the incident to its end, then hold the end state so the result can be read
            start, end, hold = c["incident_at"], c["end_at"] + 0.6, HOLD
            if key == "kill":  # the moments before the kill, in real time rather than the whole run sped up
                start = max(c["incident_at"], end - (d(i) - hold))
        plan[i] = (key, start, end, hold, max(1.0, (end - start) / max(d(i) - hold, 1.0)))
    bgs = frame_backgrounds({
        str(i): (shots[i][1], f"traces/{clips[key]['incident']}.jsonl  ·  "
                              + ("real time" if speed < 1.05 else f"shown at {speed:.1f}x speed"))
        for i, (key, start, end, hold, speed) in plan.items()
    })

    seg = OUT / "segments"
    seg.mkdir(parents=True, exist_ok=True)
    parts = []
    count = len([p for p in filled.read_text(encoding="utf-8").split("\n\n") if p.strip()])  # one scene per paragraph
    missing = [i for i in range(1, count + 1) if i not in anim.values() and i not in plan]
    if missing:
        raise SystemExit(f"narration paragraphs {missing} have no scene or footage")
    for i in range(1, count + 1):
        out = seg / f"{i:02d}.mp4"
        scene = next((k for k, j in anim.items() if j == i), None)
        if scene:
            parts.append(animated(OUT / "scenes" / f"{scene}.mp4", lengths[scene], v(i), out))
            continue
        key, start, end, hold, speed = plan[i]
        parts.append(footage(bgs[str(i)], OUT / clips[key]["file"], start, end, d(i), speed, hold, v(i), out))
        print(f"scene {i}: {key} at {speed:.2f}x", flush=True)

    listing = seg / "list.txt"
    listing.write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
    joined = OUT / "joined.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(joined)])
    final = OUT / "watchkeeper-demo.mp4"  # narration loudness normalised for online video (-16 LUFS)
    run(["ffmpeg", "-y", "-i", str(joined), "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(final)])
    total = duration(final)
    print(f"{final}: {total:.1f} s")
    rows = [f"| {i} | {label} | {plan[i][4]:.1f}x | [traces/{clips[key]['incident']}.jsonl](../traces/{clips[key]['incident']}.jsonl) |"
            for i, (key, label) in sorted(shots.items())]
    (REPO / "video" / "CLIPS.md").write_text(
        "# Which run each video clip shows\n\nWritten by `video/assemble.py` at every build. Each footage scene is a "
        f"real run; its trace is committed. Video length: {total:.1f} s.\n\n"
        "| Scene | Label on screen | Speed | Trace |\n|---|---|---|---|\n" + "\n".join(rows) + "\n", encoding="utf-8")
    return 0 if total <= 180 else 1


if __name__ == "__main__":
    sys.exit(main())

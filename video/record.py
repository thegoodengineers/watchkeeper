"""Record a real Watchkeeper run as video: how the demo video's run footage was made.

    python video/record.py --out video/out/bad-deploy.mp4 -- demo bad-deploy --live
    python video/record.py --out video/out/kill.mp4 --kill-after 25 -- demo bad-rollback --live
    python video/record.py --out video/out/trap17.mp4 -- trap-pack --only 17-ci --variant fixable --out tests/trap-pack/video

It starts `python -m watchkeeper <command>` as a separate process, and while that real run happens it
captures, every half second, the live dashboard (`watchkeeper.monitor`, reading the traces as they are written) and
the operator's terminal output. Each capture is rendered with a monospace font and encoded with ffmpeg in real time.
Nothing is scripted or edited: the frames are what the dashboard showed during the run.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from rich.console import Console, Group
from rich.panel import Panel
from rich.terminal_theme import MONOKAI
from rich.text import Text

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from watchkeeper import monitor, sandbox  # noqa: E402

COLS, ROWS = 132, 40
CELL_W, CELL_H, FONT_SIZE = 11, 22, 18
BG, FG = (24, 24, 24), (230, 230, 225)
FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
SYMBOLS = set("✓✗↶■●…→·")


def fonts() -> dict:
    mono = FONTS / "CascadiaMono.ttf" if (FONTS / "CascadiaMono.ttf").exists() else FONTS / "consola.ttf"
    bold = FONTS / "consolab.ttf"
    return {
        "regular": ImageFont.truetype(str(mono), FONT_SIZE),
        "bold": ImageFont.truetype(str(bold if bold.exists() else mono), FONT_SIZE),
        "symbol": ImageFont.truetype(str(FONTS / "seguisym.ttf"), FONT_SIZE - 2),
    }


def render_frame(renderable, f: dict) -> Image.Image:
    console = Console(width=COLS, height=ROWS, color_system="truecolor", file=io.StringIO(), legacy_windows=False)
    lines = console.render_lines(renderable, console.options.update(width=COLS, height=ROWS), pad=True)
    img = Image.new("RGB", (COLS * CELL_W, ROWS * CELL_H), BG)
    draw = ImageDraw.Draw(img)
    for y, line in enumerate(lines[:ROWS]):
        x = 0
        for seg in line:
            style = seg.style
            fg, bg = FG, None
            if style is not None:
                if style.color is not None and not style.color.is_default:
                    fg = tuple(style.color.get_truecolor(MONOKAI))
                if style.bgcolor is not None and not style.bgcolor.is_default:
                    bg = tuple(style.bgcolor.get_truecolor(MONOKAI, foreground=False))
                if style.dim:
                    fg = tuple(int(c * 0.6 + b * 0.4) for c, b in zip(fg, BG))
            for ch in seg.text:
                px, py = x * CELL_W, y * CELL_H
                if bg is not None:
                    draw.rectangle([px, py, px + CELL_W, py + CELL_H], fill=tuple(bg))
                if ch != " ":
                    font = f["symbol"] if ch in SYMBOLS else (f["bold"] if style is not None and style.bold else f["regular"])
                    draw.text((px, py + 1), ch, font=font, fill=tuple(fg))
                x += 1
    return img


def _local(line: str) -> str:
    """Show paths relative to the repo: a public video should not carry this machine's folder names."""
    for root in {str(REPO) + os.sep, str(REPO).replace("\\", "/") + "/"}:
        line = line.replace(root, "")
    return line


def operator_panel(command: str, lines: list[str]) -> Panel:
    body = Text()
    body.append(f"$ {command}\n", style="bold white")
    for line in lines[-7:]:
        body.append(_local(line)[: COLS - 6] + "\n", style="white")
    return Panel(body, title="operator terminal", border_style="dim", height=11)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kill-after", type=float, help="seconds after the incident starts to press the kill switch")
    ap.add_argument("--kill-on-write", action="store_true",
                    help="press the kill switch once a change has passed its pre-change re-check (lands during the docker command)")
    ap.add_argument("--kill-delay", type=float, default=0.0, help="seconds after that re-check to press it")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tail", type=float, default=4.0, help="seconds to keep recording after the run ends")
    ap.add_argument("--key", help="name for this clip in video/out/clips.json (used by assemble.py)")
    ap.add_argument("command", nargs=argparse.REMAINDER, help="watchkeeper command after --")
    args = ap.parse_args()
    wk_args = [a for a in args.command if a != "--"]

    frames_dir = args.out.with_suffix("")
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True)
    command = "python -m watchkeeper " + " ".join(wk_args)
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONPATH": str(REPO / "src")}
    proc = subprocess.Popen(
        [sys.executable, "-u", "-m", "watchkeeper", *wk_args],
        cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
    )
    out_lines: list[str] = []
    threading.Thread(target=lambda: [out_lines.append(l.rstrip()) for l in proc.stdout], daemon=True).start()

    f = fonts()
    started = time.time()
    known = {p.name for p in monitor.TRACES.glob("*.jsonl")}  # only show incidents from this recording
    incident_seen_at = None
    incident_end_at = None
    end_event = None
    killed = False
    ended_at = None
    services: dict = {}

    def poll_services() -> None:  # docker is slow (~2 s); poll it off the capture loop so frames stay evenly spaced
        while proc.poll() is None:
            try:
                services.update(sandbox.container_states())
            except Exception:  # noqa: BLE001 - recording must not stop on a transient docker error
                pass
            time.sleep(2)

    threading.Thread(target=poll_services, daemon=True).start()
    times: list[float] = []  # real capture time of every frame, used for encoding and for the incident markers
    i = 0
    while True:
        tick = time.time()
        incidents = [ev for ev in monitor.load_incidents() if ev and f"{ev[0]['incident']}.jsonl" not in known]
        if incidents and incident_seen_at is None:
            incident_seen_at = tick
        if incidents and incident_end_at is None and incidents[0][-1]["type"] == "incident_end":
            incident_end_at, end_event = tick, incidents[0][-1]
        press = args.kill_after and incident_seen_at and tick - incident_seen_at >= args.kill_after
        if args.kill_on_write and incidents:  # press once the change has passed its re-check: it lands mid-command
            allowed_at = next((e["ts"] for e in incidents[0]
                               if e["type"] == "recheck" and e["when"] != "before starting" and e["active"]), None)
            if allowed_at:
                from datetime import datetime
                waited = time.time() - datetime.fromisoformat(allowed_at).timestamp()
                press = press or waited >= args.kill_delay
        if press and not killed:
            # The real kill command, run exactly as an operator would, with its real output on screen.
            r = subprocess.run([sys.executable, "-m", "watchkeeper", "kill"], cwd=REPO, env=env,
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            out_lines.append("$ python -m watchkeeper kill")
            out_lines.extend(l for l in (r.stdout + r.stderr).splitlines() if l.strip())
            killed = True
        frame = Group(monitor.header(incidents, dict(services) or None), monitor.current(incidents),
                      operator_panel(command, out_lines))
        render_frame(frame, f).save(frames_dir / f"frame_{i:05d}.png")
        times.append(tick)
        i += 1
        if proc.poll() is not None and ended_at is None:
            ended_at = tick
        if ended_at is not None and tick - ended_at >= args.tail:
            break
        time.sleep(max(0.0, 0.5 - (time.time() - tick)))

    # Each frame is shown for exactly as long as it was on screen during the run, so video time equals real time.
    timing = frames_dir / "timing.txt"
    lines = []
    for n in range(i):
        dur = times[n + 1] - times[n] if n + 1 < i else 0.5
        lines += [f"file 'frame_{n:05d}.png'", f"duration {dur:.3f}"]
    lines.append(f"file 'frame_{i - 1:05d}.png'")
    timing.write_text("\n".join(lines) + "\n")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(timing),
         "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "18", str(args.out)],
        check=True,
    )
    print(f"{args.out}: {i} frames, {time.time() - started:.1f} s real time, run exit code {proc.returncode}")
    if args.key:
        index = args.out.parent / "clips.json"
        clips = json.loads(index.read_text()) if index.is_file() else {}
        clips[args.key] = {
            "file": args.out.name,
            "trigger_at": 0.0,
            "incident_at": round((incident_seen_at or times[0]) - times[0], 1),  # video time of the first frame
            "end_at": round((incident_end_at or times[-1]) - times[0], 1),
            "seconds": end_event["seconds"] if end_event else None,
            "outcome": end_event["outcome"] if end_event else None,
            "incident": end_event["incident"] if end_event else None,
        }
        index.write_text(json.dumps(clips, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

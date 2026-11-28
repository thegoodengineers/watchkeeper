"""Record a real Watchkeeper run as video: how the demo video's run footage was made.

    python video/record.py bad-deploy --live --out video/out/bad-deploy.mp4
    python video/record.py bad-deploy --live --kill-after 25   # press the kill switch 25 s into the incident

It starts `python -m watchkeeper demo <incident>` as a separate process, and while that real run happens it
captures, every half second, the live dashboard (`watchkeeper.monitor`, reading the traces as they are written) and
the operator's terminal output. Each capture is rendered with a monospace font and encoded with ffmpeg in real time.
Nothing is scripted or edited: the frames are what the dashboard showed during the run.
"""

from __future__ import annotations

import argparse
import io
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


def operator_panel(command: str, lines: list[str]) -> Panel:
    body = Text()
    body.append(f"$ {command}\n", style="bold white")
    for line in lines[-7:]:
        body.append(line[: COLS - 6] + "\n", style="white")
    return Panel(body, title="operator terminal", border_style="dim", height=11)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("incident")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--kill-after", type=float, help="seconds after the incident starts to press the kill switch")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tail", type=float, default=4.0, help="seconds to keep recording after the run ends")
    args = ap.parse_args()

    frames_dir = args.out.with_suffix("")
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True)
    command = f"python -m watchkeeper demo {args.incident}" + (" --live" if args.live else "")
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONPATH": str(REPO / "src")}
    proc = subprocess.Popen(
        [sys.executable, "-u", "-m", "watchkeeper", "demo", args.incident] + (["--live"] if args.live else []),
        cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
    )
    out_lines: list[str] = []
    threading.Thread(target=lambda: [out_lines.append(l.rstrip()) for l in proc.stdout], daemon=True).start()

    f = fonts()
    started = time.time()
    known = {p.name for p in monitor.TRACES.glob("*.jsonl")}  # only show incidents from this recording
    incident_seen_at = None
    killed = False
    ended_at = None
    services = None
    i = 0
    while True:
        tick = time.time()
        incidents = [ev for ev in monitor.load_incidents() if ev and f"{ev[0]['incident']}.jsonl" not in known]
        if incidents and incident_seen_at is None:
            incident_seen_at = tick
        if args.kill_after and incident_seen_at and not killed and tick - incident_seen_at >= args.kill_after:
            sandbox.KILL_FILE.parent.mkdir(parents=True, exist_ok=True)
            sandbox.KILL_FILE.write_text("pressed by the recorder")
            out_lines.append("$ python -m watchkeeper kill")
            out_lines.append("KILL SWITCH SET: Watchkeeper stops now; pending tool calls are cancelled.")
            killed = True
        if i % 6 == 0:
            try:
                services = sandbox.container_states()
            except Exception:  # noqa: BLE001 - recording must not stop on a transient docker error
                pass
        frame = Group(monitor.header(incidents, services), monitor.current(incidents), operator_panel(command, out_lines))
        render_frame(frame, f).save(frames_dir / f"frame_{i:05d}.png")
        i += 1
        if proc.poll() is not None and ended_at is None:
            ended_at = tick
        if ended_at is not None and tick - ended_at >= args.tail:
            break
        time.sleep(max(0.0, 0.5 - (time.time() - tick)))

    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "2", "-i", str(frames_dir / "frame_%05d.png"),
         "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "18", str(args.out)],
        check=True,
    )
    print(f"{args.out}: {i} frames, {time.time() - started:.1f} s real time, run exit code {proc.returncode}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

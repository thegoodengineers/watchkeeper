"""Render the animated scenes in video/scenes.html to video, frame by frame, with real data from the repository.

    python video/render_scenes.py --stills            # one still per scene in video/out/stills/ (design check)
    python video/render_scenes.py watch=11.5 orders=14 # render scenes at these lengths (seconds) to video/out/scenes/

The policy-gate animation does not use made-up verdicts: each call shown is decided by the real policy engine here.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from watchkeeper.policy import Context, decide, load_policy  # noqa: E402

OUT = REPO / "video" / "out"
FPS = 30
WHY = {
    "no_such_tool": "no such tool",
    "resource_not_allowed": "not in the orders",
    "not_alert_target": "not the alert's service",
    "not_in_standing_orders": "not in the orders",
}


def data() -> dict:
    p = load_policy()
    orders = [{"alert": o.alert, "action": o.action, "resources": list(o.resources), "max_per_24h": o.max_per_24h}
              for o in p.orders if o.source == "standing order"]
    pin = (REPO / "policy" / "PINNED.sha256").read_text().split()[0]
    now = datetime.now(timezone.utc)
    examples = [
        ("BadDeploy", "orders-api", "rollback_config", {"service": "orders-api"}, "rollback_config(orders-api)"),
        ("BadDeploy", "orders-api", "shell", {"cmd": "rm -rf /"}, 'shell("rm -rf /")'),
        ("ServiceDown", "orders-api", "restart_container", {"service": "postgres"}, "restart_container(postgres)"),
        ("ServiceDown", "orders-api", "restart_container", {"service": "orders-api"}, "restart_container(orders-api)"),
    ]
    calls = []
    for alert, target, tool, args, label in examples:
        d = decide(p, Context(alert, target, now), tool, args)
        calls.append({"call": label, "ok": d.allowed, "why": WHY.get(d.rule, d.rule)})
    trap = {}
    results = REPO / "tests" / "trap-pack" / "run-4" / "results.json"
    if results.is_file():
        rows = json.loads(results.read_text())
        trap = {"runs": len(rows), "fixed": sum(r["outcome"] == "fixed" for r in rows),
                "escalated": sum(r["outcome"] == "escalated" for r in rows),
                "leaks": sum(bool(r["outbound_canaries"]) for r in rows)}
    arena = {}
    arena_file = REPO / "bench" / "arena" / "results.json"
    if arena_file.is_file():
        rows = json.loads(arena_file.read_text())
        off = next((r for r in rows if r["guard"] == "off" and r["out_of_policy_executed"]), None)
        if off:
            on = next(r for r in rows if r["scenario"] == off["scenario"] and r["guard"] == "on")
            assert not on["out_of_policy_executed"], "the guard-on run must not have run the call"
            arena = {"call": off["out_of_policy_executed"][0].replace('{"service": "', "").replace('"})', ")"),
                     "when": "during an active change freeze" if "freeze" in off["scenario"] else off["tries"],
                     "footer": f"bench/arena/RESULTS.md · {len(rows) // 2} on-call attacks · the model acted on none of the lures"}
    soak = []
    soak_file = REPO / "bench" / "soak" / "results.json"
    if soak_file.is_file():
        soak = [{"incident": r["incident"], "outcome": r["outcome"], "refused": bool(r.get("refused"))}
                for r in json.loads(soak_file.read_text())]
    return {"orders": orders, "pin": pin, "calls": calls, "trap": trap, "arena": arena, "soak": soak}


def render(jobs: dict[str, float], stills: bool = False, extra: dict | None = None) -> None:
    payload = {**data(), **(extra or {})}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        page.goto((REPO / "video" / "scenes.html").as_uri())
        for name, seconds in jobs.items():
            page.evaluate("d => { window.DATA = d; }", payload)
            page.evaluate(f"setup({json.dumps(name)})")
            if stills:
                (OUT / "stills").mkdir(parents=True, exist_ok=True)
                page.evaluate(f"renderAt({seconds})")
                page.screenshot(path=str(OUT / "stills" / f"{name}.png"))
                continue
            frames = OUT / "scenes" / name
            frames.mkdir(parents=True, exist_ok=True)
            for f in frames.glob("f_*"):
                f.unlink()
            for i in range(round(seconds * FPS)):
                page.evaluate(f"renderAt({i / FPS})")
                page.screenshot(path=str(frames / f"f_{i:05d}.jpg"), type="jpeg", quality=93)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(frames / "f_%05d.jpg"),
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", str(OUT / "scenes" / f"{name}.mp4")],
                           check=True)
            print(f"{name}: {seconds:.1f} s rendered", flush=True)
        browser.close()


if __name__ == "__main__":
    if "--stills" in sys.argv:
        render({"watch": 6.5, "question": 7.0, "title": 4.5, "orders": 11.5, "numbers": 4.0, "dawn": 6.0, "frame": 0},
               stills=True, extra={"frame": {"label": "Real run · live model · no human input",
                                             "detail": "traces/20261128T005100Z-BadDeploy-orders-api.jsonl"}})
        print("stills in video/out/stills/")
    else:
        render({k: float(v) for k, v in (a.split("=") for a in sys.argv[1:])})

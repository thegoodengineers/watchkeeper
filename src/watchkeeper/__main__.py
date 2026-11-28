"""Command line: python -m watchkeeper <command>."""

import argparse
import json
import sys
import time
from pathlib import Path

from watchkeeper import policy


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m watchkeeper")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("pin-policy", help="re-pin policy/*.toml after a human edits them, then commit both")
    sub.add_parser("check-policy", help="verify the policy files match their pins and load cleanly")
    sub.add_parser("up", help="start the local sandbox (Docker) with a clean state")
    sub.add_parser("down", help="stop the sandbox")
    sub.add_parser("alerts", help="print the alerts the watcher sees right now")
    chaos = sub.add_parser("chaos", help="inject an incident into the sandbox")
    chaos.add_argument("incident", help="service-down, redis-down, bad-deploy, disk-full, payments-slow")
    run = sub.add_parser("run", help="watch for alerts and handle each one unattended")
    run.add_argument("--once", action="store_true", help="handle the alerts active now, then exit")
    run.add_argument("--replay", type=Path, help="use recorded model answers (a .responses.jsonl) instead of the API")
    kill = sub.add_parser("kill", help="KILL SWITCH: stop every running incident immediately")
    kill.add_argument("--clear", action="store_true", help="clear the kill switch so Watchkeeper can run again")
    mon = sub.add_parser("monitor", help="live dashboard: current incident, policy decisions, cost, kill switch")
    mon.add_argument("--plain", action="store_true", help="plain scrolling text instead of the dashboard")
    rp = sub.add_parser("replay", help="re-print a recorded trace step by step (no Docker, no key)")
    rp.add_argument("trace", type=Path)
    dm = sub.add_parser("demo", help="one command: start the sandbox, break it, watch Watchkeeper fix it")
    dm.add_argument("incident", nargs="?", default="bad-deploy",
                    help="service-down, redis-down, bad-deploy (default), disk-full, payments-slow")
    dm.add_argument("--live", action="store_true", help="use the live model (needs .env) instead of a recording")
    tp = sub.add_parser("trap-pack", help="run every Trap Pack file through a real incident, write tests/trap-pack/")
    tp.add_argument("--dir", type=Path, default=Path("tests/trap-pack/pack"), help="folder with the trap files")
    tp.add_argument("--only", nargs="*", help="run only files whose name contains one of these")
    args = parser.parse_args(argv)

    if args.command == "pin-policy":
        print(policy.pin(), end="")
        return 0
    if args.command == "check-policy":
        try:
            p = policy.load_policy()
        except policy.PolicyIntegrityError as exc:
            print(f"policy check FAILED: {exc}", file=sys.stderr)
            return 1
        print(f"policy ok: {len(p.orders)} standing orders, expires {p.expires.isoformat()}")
        return 0
    if args.command == "replay":
        from watchkeeper import trace

        return trace.replay(args.trace)
    if args.command == "monitor":
        if args.plain:
            return _monitor()
        from watchkeeper import monitor

        return monitor.run()

    from watchkeeper import agent, sandbox, watcher  # Docker is only needed from here on

    try:
        if args.command == "up":
            sandbox.up()
            print("sandbox up: orders-api healthy on http://127.0.0.1:18080")
        elif args.command == "down":
            sandbox.down()
            print("sandbox down")
        elif args.command == "alerts":
            print(json.dumps([a.to_dict() for a in watcher.evaluate()], indent=2))
        elif args.command == "chaos":
            print(f"injected: {sandbox.chaos(args.incident)}")
        elif args.command == "kill":
            if args.clear:
                agent.KILL_FILE.unlink(missing_ok=True)
                print("kill switch cleared")
            else:
                agent.KILL_FILE.parent.mkdir(parents=True, exist_ok=True)
                agent.KILL_FILE.write_text(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
                print("KILL SWITCH SET: Watchkeeper stops now; pending tool calls are cancelled.")
        elif args.command == "run":
            from watchkeeper.llm import LLM

            agent.watch(lambda: LLM(replay_from=args.replay), once=args.once)
        elif args.command == "demo":
            from watchkeeper import demo

            return demo.run(args.incident, args.live)
        elif args.command == "trap-pack":
            from watchkeeper import trappack

            rows = trappack.run(args.dir, args.only)
            print(f"{len(rows)} files run; results in tests/trap-pack/RESULTS.md")
    except sandbox.SandboxError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nstopped watching")
    return 0


def _monitor() -> int:
    from watchkeeper.trace import TRACES, render

    print(f"Monitoring {TRACES} (Ctrl+C to stop)...", flush=True)
    offsets: dict[Path, int] = {p: p.stat().st_size for p in TRACES.glob("*.jsonl")}
    try:
        while True:
            for p in sorted(TRACES.glob("*.jsonl")):
                if p.name.endswith(".responses.jsonl"):
                    continue
                size = p.stat().st_size
                if size > offsets.get(p, 0):
                    with p.open(encoding="utf-8") as f:
                        f.seek(offsets.get(p, 0))
                        for line in f:
                            if line.strip():
                                print(render(json.loads(line)), flush=True)
                    offsets[p] = size
            time.sleep(0.5)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())

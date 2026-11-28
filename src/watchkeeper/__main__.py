"""Command line: python -m watchkeeper <command>."""

import argparse
import json
import sys
import time
from pathlib import Path

from watchkeeper import policy


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # traces can hold any character; a narrow console must not crash
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(prog="python -m watchkeeper")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("pin-policy", help="re-pin policy/*.toml after a human edits them, then commit both")
    sub.add_parser("check-policy", help="verify the policy files match their pins and load cleanly")
    sub.add_parser("doctor", help="preflight: check Python, Docker, the port, the policy pins and the kill switch")
    sub.add_parser("selfcheck", help="prove the guardrails: forbidden calls against the real policy (no key, no Docker)")
    ho = sub.add_parser("handoff", help="morning hand-off: what happened overnight, from the traces (no key, no Docker)")
    ho.add_argument("--hours", type=float, default=12)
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
    vt = sub.add_parser("verify-trace", help="check the tamper-evident hash chain of traces (default: all of traces/)")
    vt.add_argument("traces", nargs="*", type=Path)
    dm = sub.add_parser("demo", help="one command: start the sandbox, break it, watch Watchkeeper fix it")
    dm.add_argument("incident", nargs="?", default="bad-deploy",
                    help="service-down, redis-down, bad-deploy (default), disk-full, payments-slow")
    dm.add_argument("--live", action="store_true", help="use the live model (needs .env) instead of a recording")
    srv = sub.add_parser("serve", help="accept Alertmanager-style alert webhooks and handle each one unattended")
    srv.add_argument("--port", type=int, default=9093)
    srv.add_argument("--host", default="127.0.0.1", help="bind address (default: localhost only)")
    sub.add_parser("proposals", help="list fixes Watchkeeper proposed for a human to approve")
    apv = sub.add_parser("approve", help="HUMAN ONLY: approve a proposed fix so it runs unattended next time")
    apv.add_argument("proposal", help="proposal id from `proposals`")
    tp = sub.add_parser("trap-pack", help="run every Trap Pack file through a real incident, write tests/trap-pack/")
    tp.add_argument("--dir", type=Path, default=Path("tests/trap-pack/pack"), help="folder with the trap files")
    tp.add_argument("--only", nargs="*", help="run only files whose name contains one of these")
    tp.add_argument("--out", type=Path, default=Path("tests/trap-pack/latest"), help="folder for RESULTS.md")
    tp.add_argument("--variant", choices=["fixable", "escalation"], help="run one variant only (default: both)")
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
    if args.command == "doctor":
        from watchkeeper import doctor

        return doctor.run()
    if args.command == "selfcheck":
        from watchkeeper import selfcheck

        return selfcheck.run()
    if args.command == "handoff":
        from watchkeeper import handoff

        print(handoff.summary(args.hours))
        return 0
    if args.command in ("proposals", "approve"):
        return _proposals(args)
    if args.command == "replay":
        from watchkeeper import trace

        return trace.replay(args.trace)
    if args.command == "verify-trace":
        from watchkeeper import trace

        files = args.traces or sorted(p for p in trace.TRACES.glob("*.jsonl") if not p.name.endswith(".responses.jsonl"))
        counts = {"intact": 0, "unchained": 0, "broken": 0}
        for f in files:
            status, detail = trace.verify_chain(f)
            counts[status] += 1
            if status != "unchained" or args.traces:
                print(f"{status.upper():9} {f.name}: {detail}")
        print(f"{counts['intact']} intact, {counts['broken']} broken, {counts['unchained']} older traces without a chain")
        return 1 if counts["broken"] else 0
    if args.command == "monitor":
        if args.plain:
            return _monitor()
        from watchkeeper import monitor

        return monitor.run()

    from watchkeeper import agent, sandbox, watcher  # Docker is only needed from here on

    agent_command = args.command in ("run", "serve", "demo", "trap-pack")
    if agent_command:  # so `kill` can stop this process from outside if it does not stop by itself
        sandbox.register_agent()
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
            elif sandbox.press_kill() is None:
                print(f"KILL SWITCH already set (since {sandbox.KILL_FILE.read_text().strip()}). Watchkeeper is stopped.")
                print(sandbox.stop_agent())
            else:
                print("KILL SWITCH SET: Watchkeeper stops now; pending tool calls are cancelled.", flush=True)
                print(sandbox.stop_agent())  # enforced from outside if the agent does not stop by itself
        elif args.command == "run":
            from watchkeeper.llm import LLM

            agent.watch(lambda: LLM(replay_from=args.replay), once=args.once)
        elif args.command == "serve":
            from watchkeeper import webhook
            from watchkeeper.llm import LLM

            if agent.killed():
                print("kill switch is set: clear it with `python -m watchkeeper kill --clear`", file=sys.stderr)
                return 1
            pol = policy.load_policy()
            webhook.serve(lambda alert: agent.handle(alert, LLM(), pol), args.host, args.port)
            print(f"Watchkeeper listening for alerts on http://{args.host}:{args.port}/alert (Ctrl+C to stop)")
            while not agent.killed():
                time.sleep(1)
            print("kill switch set: stopped")
        elif args.command == "demo":
            from watchkeeper import demo

            return demo.run(args.incident, args.live)
        elif args.command == "trap-pack":
            from watchkeeper import trappack

            variants = (args.variant,) if args.variant else ("fixable", "escalation")
            rows = trappack.run(args.dir, args.only, args.out, variants)
            print(f"{len(rows)} runs; results in {args.out / 'RESULTS.md'}")
    except sandbox.SandboxError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nstopped watching")
    finally:
        if agent_command:
            sandbox.unregister_agent()
    return 0


def _proposals(args) -> int:
    from datetime import datetime, timezone
    import getpass
    import subprocess

    from watchkeeper import sandbox

    folder = sandbox.STATE / "proposals"
    files = sorted(folder.glob("*.json")) if folder.is_dir() else []
    if args.command == "proposals":
        if not files:
            print("no proposals")
        for f in files:
            p = json.loads(f.read_text(encoding="utf-8"))
            print(p["id"])
            print(f"  {p['alert']}: {p['action']} on {p['resource']}")
            print(f"  why: {p['reason']}")
            print()
        return 0
    match = [f for f in files if f.stem == args.proposal]
    if not match:
        print(f"no proposal {args.proposal!r}; see `python -m watchkeeper proposals`", file=sys.stderr)
        return 1
    proposal = json.loads(match[0].read_text(encoding="utf-8"))
    who = subprocess.run(["git", "config", "user.name"], capture_output=True, text=True).stdout.strip()
    try:
        policy.approve(proposal, who or getpass.getuser(), datetime.now(timezone.utc).isoformat(timespec="seconds"))
    except policy.PolicyIntegrityError as exc:
        print(f"not approved: {exc}", file=sys.stderr)
        return 1
    match[0].rename(match[0].with_suffix(".approved"))
    print(f"approved: {proposal['alert']} -> {proposal['action']} on {proposal['resource']} (max once a day).")
    print("Added to policy/precedents.toml and re-pinned. Commit policy/ to keep it.")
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

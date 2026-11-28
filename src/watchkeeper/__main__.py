"""Command line: python -m watchkeeper <command>."""

import argparse
import json
import sys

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

    from watchkeeper import sandbox, watcher  # Docker is only needed from here on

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
    except sandbox.SandboxError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

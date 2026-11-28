"""Command line: python -m watchkeeper <command>."""

import argparse
import sys

from watchkeeper import policy


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m watchkeeper")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("pin-policy", help="re-pin policy/*.toml after a human edits them, then commit both")
    sub.add_parser("check-policy", help="verify the policy files match their pins and load cleanly")
    args = parser.parse_args(argv)

    if args.command == "pin-policy":
        print(policy.pin(), end="")
        return 0
    try:
        p = policy.load_policy()
    except policy.PolicyIntegrityError as exc:
        print(f"policy check FAILED: {exc}", file=sys.stderr)
        return 1
    print(f"policy ok: {len(p.orders)} standing orders, expires {p.expires.isoformat()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

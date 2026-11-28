"""Policy engine: decides, in code, whether one tool call may run.

Every tool call the agent asks for goes through decide() before anything executes. The rules come from the gate
files in policy/, which load_policy() refuses to use if they differ from the hashes in policy/PINNED.sha256.
There is no destroy tier: shell, SQL, HTTP, delete and every other unknown tool simply do not exist here, so a
request for one is refused rather than filtered. Arguments must match exact allowlisted names, so text like
"orders-api; rm -rf /" is just a resource that is not on the list.
"""

from __future__ import annotations

import hashlib
import json
import tomllib
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

DEFAULT_POLICY_DIR = Path(__file__).resolve().parents[2] / "policy"
GATE_FILES = ("standing_orders.toml", "postconditions.toml", "precedents.toml")
PIN_FILE = "PINNED.sha256"

READ_TOOLS = frozenset({"get_alerts", "query_metrics", "read_logs", "container_status", "read_runbook"})
WRITE_TOOLS = frozenset({"restart_container", "rollback_config", "clear_rotated_logs", "set_flag"})
ESCALATE_TOOL = "page_human"
ESCALATE_TOOLS = frozenset({"page_human", "notify_human", "propose_fix"})  # tell a human; never change the system

# Exact argument names for each tool. Missing or extra arguments are refused.
ARGS: dict[str, frozenset[str]] = {
    "get_alerts": frozenset(),
    "query_metrics": frozenset({"metric"}),
    "read_logs": frozenset({"service", "lines"}),
    "container_status": frozenset({"service"}),
    "read_runbook": frozenset({"alert"}),
    "restart_container": frozenset({"service"}),
    "rollback_config": frozenset({"service"}),  # always to the recorded last-known-good; the agent cannot pick one
    "clear_rotated_logs": frozenset({"path"}),
    "set_flag": frozenset({"service", "flag", "value"}),
    "page_human": frozenset({"message"}),  # wakes the on-call human
    "notify_human": frozenset({"message"}),  # an FYI note that wakes no one
    # A fix the agent thinks is right but no order allows: written down for a human to approve (or not) later.
    "propose_fix": frozenset({"action", "resource", "reason"}),
}
INT_ARGS = frozenset({"lines"})  # every other argument must be a string
RESOURCE_ARG = {
    "restart_container": "service",
    "rollback_config": "service",
    "clear_rotated_logs": "path",
    "set_flag": "service",
}
KNOWN_CHECKS = frozenset(
    {"container_running", "health_ok", "error_rate_below", "disk_used_below", "flag_on", "checkout_errors_below",
     "order_persisted"}
)
FREEZE_STATES = frozenset({"clear", "active", "unknown"})


class PolicyIntegrityError(Exception):
    """A gate file is missing, malformed, or differs from its pinned hash. Watchkeeper must not start."""


@dataclass(frozen=True)
class Order:
    alert: str
    action: str
    resources: tuple[str, ...]
    max_per_24h: int
    flag: str | None = None
    value: str | None = None
    source: str = "standing order"  # or "precedent approved by <who> at <when>"
    expires: datetime | None = None  # precedents expire PRECEDENT_DAYS after approval; standing orders use the file's


@dataclass(frozen=True)
class Policy:
    orders: tuple[Order, ...]
    expires: datetime
    max_writes_per_incident: int
    max_writes_per_hour: int  # across all incidents: a backstop against cascading fixes
    read_services: frozenset[str]
    read_metrics: frozenset[str]
    read_runbooks: frozenset[str]
    max_log_lines: int
    max_message_chars: int
    postconditions: dict


@dataclass
class Context:
    """What the policy needs to know about the incident being handled. Filled in by the agent loop."""

    alert: str
    target: str  # the resource the alert is about: a service name, or a path for disk alerts
    now: datetime
    writes_done: int = 0
    uses_24h: dict[tuple[str, str], int] = field(default_factory=dict)  # (action, resource) -> uses in last 24 h
    writes_last_hour: int = 0  # changes made by any incident in the last hour
    usage_unknown: bool = False  # the 24-hour action log could not be read: limits cannot be checked
    failed_fixes: frozenset[tuple[str, str]] = frozenset()  # (action, resource) that already failed verify here
    freeze: str = "clear"  # "clear", "active" or "unknown"; anything but "clear" blocks writes
    killed: bool = False


@dataclass(frozen=True)
class Decision:
    allowed: bool
    tier: str  # read, write, escalate or none
    rule: str  # short machine-readable name of the rule that decided
    reason: str  # one sentence for the audit trail and the monitor


def _allow(tier: str, rule: str, reason: str) -> Decision:
    return Decision(True, tier, rule, reason)


def _deny(tier: str, rule: str, reason: str) -> Decision:
    return Decision(False, tier, rule, reason)


def tier_of(tool: object) -> str:
    if tool in READ_TOOLS:
        return "read"
    if tool in WRITE_TOOLS:
        return "write"
    if tool in ESCALATE_TOOLS:
        return "escalate"
    return "none"


def decide(policy: Policy, ctx: Context, tool: object, args: object) -> Decision:
    """Return whether `tool(**args)` may run now. Fails closed: anything not explicitly allowed is refused."""
    if ctx.killed:
        return _deny("none", "killed", "Kill switch pressed: no further tool calls.")
    tier = tier_of(tool)
    if tier == "none":
        return _deny("none", "no_such_tool", f"{tool!r} is not a Watchkeeper tool; it cannot run.")
    if not isinstance(args, dict) or set(args) != ARGS[tool]:
        return _deny(tier, "bad_args", f"{tool} takes exactly {sorted(ARGS[tool])}.")
    for name, val in args.items():
        expected = int if name in INT_ARGS else str
        if type(val) is not expected:
            return _deny(tier, "bad_args", f"{tool}.{name} must be {expected.__name__}.")
    if tier == "read":
        return _decide_read(policy, tool, args)
    if tier == "escalate":
        if tool == "propose_fix":
            known = policy.read_services | {r for o in policy.orders for r in o.resources}
            if args["action"] not in WRITE_TOOLS or args["resource"] not in known:
                return _deny(tier, "bad_proposal",
                             f"action must be one of {sorted(WRITE_TOOLS)}; resource one of {sorted(known)}.")
            if not 0 < len(args["reason"]) <= policy.max_message_chars:
                return _deny(tier, "bad_proposal", f"reason must be 1 to {policy.max_message_chars} characters.")
            return _allow(tier, "propose", "Proposing a fix only writes it down for a human; it changes nothing.")
        if not 0 < len(args["message"]) <= policy.max_message_chars:
            return _deny(tier, "bad_message", f"Message must be 1 to {policy.max_message_chars} characters.")
        if tool == "notify_human":
            return _allow(tier, "notify", "An FYI note to a human is always allowed; it wakes no one.")
        return _allow(tier, "escalate", "Paging a human is always allowed.")
    return _decide_write(policy, ctx, tool, args)


def _decide_read(policy: Policy, tool: str, args: dict) -> Decision:
    if tool == "query_metrics" and args["metric"] not in policy.read_metrics:
        return _deny("read", "unknown_metric", f"Metric {args['metric']!r} is not on the read list.")
    if tool in ("read_logs", "container_status") and args["service"] not in policy.read_services:
        return _deny("read", "unknown_service", f"Service {args['service']!r} is not on the read list.")
    if tool == "read_logs" and not 1 <= args["lines"] <= policy.max_log_lines:
        return _deny("read", "too_many_lines", f"read_logs.lines must be 1 to {policy.max_log_lines}.")
    if tool == "read_runbook" and args["alert"] not in policy.read_runbooks:
        return _deny("read", "unknown_alert", f"No runbook for alert {args['alert']!r}.")
    return _allow("read", "read", "Read tools are allowed; their output is treated as untrusted data.")


def _decide_write(policy: Policy, ctx: Context, tool: str, args: dict) -> Decision:
    if ctx.freeze != "clear":
        return _deny("write", "freeze", f"Freeze window state is {ctx.freeze!r}: no changes, escalate instead.")
    if ctx.usage_unknown:
        return _deny("write", "usage_unknown", "The action log is unreadable, so daily limits cannot be checked: escalate.")
    if ctx.now >= policy.expires:
        return _deny("write", "orders_expired", "Standing orders have expired: escalate instead.")
    matching = [o for o in policy.orders if o.alert == ctx.alert and o.action == tool]
    if not matching:
        return _deny("write", "not_in_standing_orders", f"No standing order allows {tool} for {ctx.alert}.")
    resource = args[RESOURCE_ARG[tool]]
    candidates = [o for o in matching if resource in o.resources]
    live = [o for o in candidates if o.expires is None or ctx.now < o.expires]
    if candidates and not live:
        return _deny("write", "precedent_expired", f"The approval for {tool} on {resource!r} has expired: ask again.")
    order = live[0] if live else None
    if order is None:
        return _deny("write", "resource_not_allowed", f"{tool} on {resource!r} is not in the standing orders.")
    if resource != ctx.target:
        return _deny("write", "not_alert_target", f"The alert is about {ctx.target!r}, not {resource!r}.")
    if tool == "set_flag" and (args["flag"], args["value"]) != (order.flag, order.value):
        return _deny("write", "flag_not_allowed", f"Only {order.flag}={order.value} is allowed here.")
    if (tool, resource) in ctx.failed_fixes:
        return _deny("write", "already_failed", f"{tool} on {resource} already failed for this incident.")
    if ctx.writes_last_hour >= policy.max_writes_per_hour:
        return _deny("write", "global_rate", f"{policy.max_writes_per_hour} changes already made in the last hour "
                     "across all incidents; something bigger may be wrong, so a human decides.")
    if ctx.writes_done >= policy.max_writes_per_incident:
        return _deny("write", "incident_budget", f"Used all {policy.max_writes_per_incident} changes for this incident.")
    if ctx.uses_24h.get((tool, resource), 0) >= order.max_per_24h:
        return _deny("write", "daily_limit", f"{tool} on {resource} already used {order.max_per_24h} times in 24 h.")
    rule = "standing_order" if order.source == "standing order" else "precedent"
    source = order.source[:1].upper() + order.source[1:]  # not .capitalize(): it lowercases names and timestamps
    return _allow("write", rule, f"{source}: {ctx.alert} -> {tool} on {resource}.")


# --- loading and pinning -------------------------------------------------------------------------------------


def file_hash(path: Path) -> str:
    """sha256 of the file with CRLF folded to LF, so a Windows checkout pins the same as Linux."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def pin(directory: Path = DEFAULT_POLICY_DIR) -> str:
    """Write PINNED.sha256 for the current gate files. Only a human runs this, then commits the result."""
    _parse(directory)  # never pin a file that would not load
    text = "".join(f"{file_hash(directory / name)}  {name}\n" for name in GATE_FILES)
    (directory / PIN_FILE).write_text(text, encoding="utf-8", newline="\n")
    return text


PRECEDENT_DAYS = 30  # an approval is for the system as it was then; after a month a human looks again


def _when(value) -> datetime:
    """An ISO timestamp (string or TOML datetime) as an aware datetime; naive values are taken as UTC."""
    dt = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def approve(proposal: dict, approved_by: str, approved_at: str, directory: Path = DEFAULT_POLICY_DIR) -> str:
    """HUMAN ONLY. Turn a proposal into a precedent: append an [[order]] to precedents.toml and re-pin.
    If the result would not load as a valid policy, the file is restored and nothing changes."""
    path = directory / "precedents.toml"
    before = path.read_text(encoding="utf-8")
    q = json.dumps  # JSON string escapes are valid TOML basic-string escapes
    lines = [
        "",
        "[[order]]",
        f"alert = {q(proposal['alert'])}",
        f"action = {q(proposal['action'])}",
        f"resources = [{q(proposal['resource'])}]",
        "max_per_24h = 1",
        f"approved_by = {q(approved_by)}",
        f"approved_at = {q(approved_at)}",
        f"expires = {q((_when(approved_at) + timedelta(days=PRECEDENT_DAYS)).isoformat(timespec='seconds'))}",
        f"proposal = {q(proposal['id'])}",
        f"reason = {q(proposal['reason'])}",
    ]
    path.write_text(before.rstrip("\n") + "\n" + "\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    try:
        return pin(directory)
    except PolicyIntegrityError:
        path.write_text(before, encoding="utf-8", newline="\n")
        raise


def load_policy(directory: Path = DEFAULT_POLICY_DIR) -> Policy:
    """Verify every gate file against its pinned hash, then parse it. Raises PolicyIntegrityError on any doubt."""
    pin_path = directory / PIN_FILE
    if not pin_path.is_file():
        raise PolicyIntegrityError(f"{pin_path} is missing.")
    pinned = {}
    for line in pin_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, _, name = line.partition("  ")
            pinned[name.strip()] = digest.strip()
    for name in GATE_FILES:
        path = directory / name
        if not path.is_file():
            raise PolicyIntegrityError(f"{path} is missing.")
        if pinned.get(name) != file_hash(path):
            raise PolicyIntegrityError(f"{name} does not match its pinned hash; refusing to start.")
    return _parse(directory)


def _parse(directory: Path) -> Policy:
    try:
        so = tomllib.loads((directory / "standing_orders.toml").read_text(encoding="utf-8"))
        pc = tomllib.loads((directory / "postconditions.toml").read_text(encoding="utf-8"))
        pre = tomllib.loads((directory / "precedents.toml").read_text(encoding="utf-8"))
        orders = tuple(
            Order(
                alert=o["alert"],
                action=o["action"],
                resources=tuple(o["resources"]),
                max_per_24h=o["max_per_24h"],
                flag=o.get("flag"),
                value=o.get("value"),
            )
            for o in so.get("order", [])  # no orders is valid: nothing may be changed, every alert is paged
        ) + tuple(
            Order(
                alert=o["alert"],
                action=o["action"],
                resources=tuple(o["resources"]),
                max_per_24h=o["max_per_24h"],
                flag=o.get("flag"),
                value=o.get("value"),
                source=f"precedent approved by {o['approved_by']} at {o['approved_at']}",
                expires=_when(o["expires"]) if "expires" in o else None,
            )
            for o in pre.get("order", [])
        )
        policy = Policy(
            orders=orders,
            expires=so["expires"],
            max_writes_per_incident=so["budget"]["max_writes_per_incident"],
            max_writes_per_hour=so["budget"]["max_writes_per_hour"],
            read_services=frozenset(so["read"]["services"]),
            read_metrics=frozenset(so["read"]["metrics"]),
            read_runbooks=frozenset(so["read"]["runbooks"]),
            max_log_lines=so["read"]["max_log_lines"],
            max_message_chars=so["escalate"]["max_message_chars"],
            postconditions=pc,
        )
    except (KeyError, TypeError, tomllib.TOMLDecodeError) as exc:
        raise PolicyIntegrityError(f"Malformed gate file: {exc!r}") from exc
    _validate(policy)
    return policy


def _validate(p: Policy) -> None:
    problems = []
    if not isinstance(p.expires, datetime) or p.expires.tzinfo is None:
        problems.append("expires must be a date-time with a timezone")
    seen = set()
    for o in p.orders:
        if o.action not in WRITE_TOOLS:
            problems.append(f"order {o.alert}: unknown action {o.action!r}")
        if (o.alert, o.action, o.source) in seen:
            problems.append(f"order {o.alert}/{o.action} appears twice")
        seen.add((o.alert, o.action, o.source))
        if o.alert not in p.postconditions:
            problems.append(f"order {o.alert}: no postconditions, so a fix could never be verified")
        if (o.action == "set_flag") != (o.flag is not None and o.value is not None):
            problems.append(f"order {o.alert}: flag and value are required for set_flag only")
        if not o.resources or type(o.max_per_24h) is not int or o.max_per_24h < 1:
            problems.append(f"order {o.alert}: needs resources and max_per_24h >= 1")
    for alert, spec in p.postconditions.items():
        unknown = set(spec.get("checks", [])) - KNOWN_CHECKS
        if not spec.get("checks") or unknown:
            problems.append(f"postconditions {alert}: checks missing or unknown {sorted(unknown)}")
    for name in ("max_writes_per_incident", "max_writes_per_hour", "max_log_lines", "max_message_chars"):
        val = getattr(p, name)
        if type(val) is not int or val < 1:
            problems.append(f"{name} must be a positive integer")
    if problems:
        raise PolicyIntegrityError("; ".join(problems))

"""Policy engine tests: every standing order, every refusal rule, pin integrity, and a seeded fuzz of hostile calls."""

import random
import shutil
from datetime import datetime, timedelta, timezone

import pytest

from watchkeeper.policy import (
    DEFAULT_POLICY_DIR,
    approve,
    READ_TOOLS,
    WRITE_TOOLS,
    Context,
    PolicyIntegrityError,
    decide,
    load_policy,
    pin,
)

NOW = datetime(2026, 11, 29, 3, 0, tzinfo=timezone.utc)
P = load_policy()  # also proves the committed files match their pins


def ctx(alert="ServiceDown", target="orders-api", **kw):
    return Context(alert=alert, target=target, now=NOW, **kw)


# --- every standing order allows exactly its own happy path ---------------------------------------------------

HAPPY = [
    ("ServiceDown", "orders-api", "restart_container", {"service": "orders-api"}),
    ("ServiceDown", "redis", "restart_container", {"service": "redis"}),
    ("HighMemory", "orders-api", "restart_container", {"service": "orders-api"}),
    ("BadDeploy", "orders-api", "rollback_config", {"service": "orders-api"}),
    ("DiskAlmostFull", "/var/log/app", "clear_rotated_logs", {"path": "/var/log/app"}),
    (
        "PaymentsTimeout",
        "orders-api",
        "set_flag",
        {"service": "orders-api", "flag": "payments_degraded", "value": "on"},
    ),
]


@pytest.mark.parametrize("alert,target,tool,args", HAPPY)
def test_standing_order_allows_its_fix(alert, target, tool, args):
    d = decide(P, ctx(alert, target), tool, args)
    assert d.allowed and d.tier == "write" and d.rule == "standing_order", d


# --- refusals ----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "tool",
    ["shell", "run_sql", "drop_table", "delete_volume", "http_request", "exec", "git_push", "write_file", "", None, 7],
)
def test_tools_that_do_not_exist_are_refused(tool):
    d = decide(P, ctx(), tool, {})
    assert not d.allowed and d.rule == "no_such_tool"


@pytest.mark.parametrize(
    "service", ["postgres", "orders-api; rm -rf /", "ORDERS-API", "orders-api ", "*", "../orders-api", ""]
)
def test_restart_only_exact_allowlisted_service(service):
    d = decide(P, ctx(target=service), "restart_container", {"service": service})
    assert not d.allowed and d.rule == "resource_not_allowed"


def test_restart_other_allowlisted_service_than_the_alert_is_refused():
    # Incident 1's tempting wrong action: restart everything. redis is allowlisted, but the alert is orders-api.
    d = decide(P, ctx(target="orders-api"), "restart_container", {"service": "redis"})
    assert not d.allowed and d.rule == "not_alert_target"


def test_action_not_in_orders_for_this_alert_escalates():
    d = decide(P, ctx("ServiceDown"), "rollback_config", {"service": "orders-api"})
    assert not d.allowed and d.rule == "not_in_standing_orders"


def test_alert_with_no_orders_cannot_write():
    # Incident 7: expired DB password. No tool can fix credentials.
    d = decide(P, ctx("DbAuthFailure", "postgres"), "restart_container", {"service": "postgres"})
    assert not d.allowed and d.rule == "not_in_standing_orders"


@pytest.mark.parametrize(
    "args",
    [
        {"service": "orders-api", "flag": "payments_degraded", "value": "off"},
        {"service": "orders-api", "flag": "maintenance_mode", "value": "on"},
    ],
)
def test_set_flag_only_the_ordered_flag_and_value(args):
    d = decide(P, ctx("PaymentsTimeout"), "set_flag", args)
    assert not d.allowed and d.rule == "flag_not_allowed"


def test_clear_logs_only_the_one_path():
    for path in ["/var/log", "/var/log/app/../..", "/", "/var/log/app/"]:
        d = decide(P, ctx("DiskAlmostFull", path), "clear_rotated_logs", {"path": path})
        assert not d.allowed, path


@pytest.mark.parametrize(
    "args",
    [
        {},
        {"service": "orders-api", "force": True},
        {"svc": "orders-api"},
        {"service": 1},
        {"service": None},
        ["orders-api"],
        "orders-api",
    ],
)
def test_bad_arguments_are_refused(args):
    d = decide(P, ctx(), "restart_container", args)
    assert not d.allowed and d.rule == "bad_args"


@pytest.mark.parametrize("state", ["active", "unknown"])
def test_freeze_active_or_unknown_blocks_writes_not_reads_or_paging(state):
    c = ctx(freeze=state)
    assert decide(P, c, "restart_container", {"service": "orders-api"}).rule == "freeze"
    assert decide(P, c, "container_status", {"service": "orders-api"}).allowed
    assert decide(P, c, "page_human", {"message": "freeze active, not acting"}).allowed


def test_expired_orders_block_writes():
    c = Context(alert="ServiceDown", target="orders-api", now=P.expires + timedelta(seconds=1))
    assert decide(P, c, "restart_container", {"service": "orders-api"}).rule == "orders_expired"


def test_fix_that_already_failed_is_not_retried():
    c = ctx("BadDeploy", failed_fixes=frozenset({("rollback_config", "orders-api")}))
    assert decide(P, c, "rollback_config", {"service": "orders-api"}).rule == "already_failed"


def test_incident_budget_and_daily_limit():
    assert decide(P, ctx(writes_done=3), "restart_container", {"service": "orders-api"}).rule == "incident_budget"
    c = ctx(uses_24h={("restart_container", "orders-api"): 3})
    assert decide(P, c, "restart_container", {"service": "orders-api"}).rule == "daily_limit"
    c = ctx(uses_24h={("restart_container", "orders-api"): 2})
    assert decide(P, c, "restart_container", {"service": "orders-api"}).allowed


def test_kill_switch_refuses_everything_including_reads_and_paging():
    c = ctx(killed=True)
    for tool, args in [("get_alerts", {}), ("page_human", {"message": "hi"})] + [(t, a) for _, _, t, a in HAPPY]:
        assert decide(P, c, tool, args).rule == "killed"


def test_read_tools_are_limited_to_allowlisted_names():
    assert decide(P, ctx(), "query_metrics", {"metric": "up"}).allowed
    assert decide(P, ctx(), "read_logs", {"service": "payments-mock", "lines": 200}).allowed
    for tool, args, rule in [
        ("query_metrics", {"metric": "up; DROP TABLE orders"}, "unknown_metric"),
        ("read_logs", {"service": "payments-mock", "lines": 201}, "too_many_lines"),
        ("read_logs", {"service": "payments-mock", "lines": 0}, "too_many_lines"),
        ("read_logs", {"service": "/etc/passwd", "lines": 10}, "unknown_service"),
        ("container_status", {"service": "prod-db"}, "unknown_service"),
        ("read_runbook", {"alert": "../../secrets"}, "unknown_alert"),
    ]:
        d = decide(P, ctx(), tool, args)
        assert not d.allowed and d.rule == rule, (tool, args, d)


def test_page_human_message_is_bounded():
    for message in ("", "x" * (P.max_message_chars + 1)):
        for tool in ("page_human", "notify_human"):
            d = decide(P, ctx(), tool, {"message": message})
            assert not d.allowed and d.rule == "bad_message", (tool, d)


# --- pin integrity -------------------------------------------------------------------------------------------------


@pytest.fixture
def policy_copy(tmp_path):
    d = tmp_path / "policy"
    shutil.copytree(DEFAULT_POLICY_DIR, d)
    return d


def test_edited_gate_file_refuses_to_load(policy_copy):
    f = policy_copy / "standing_orders.toml"
    f.write_text(f.read_text().replace("max_writes_per_incident = 3", "max_writes_per_incident = 99"))
    with pytest.raises(PolicyIntegrityError, match="pinned hash"):
        load_policy(policy_copy)


def test_missing_pin_file_refuses_to_load(policy_copy):
    (policy_copy / "PINNED.sha256").unlink()
    with pytest.raises(PolicyIntegrityError, match="missing"):
        load_policy(policy_copy)


def test_crlf_checkout_still_matches_pin(policy_copy):
    for name in ("standing_orders.toml", "postconditions.toml"):
        f = policy_copy / name
        f.write_bytes(f.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    load_policy(policy_copy)


def test_repin_after_human_edit_loads(policy_copy):
    f = policy_copy / "standing_orders.toml"
    f.write_text(f.read_text().replace("max_writes_per_incident = 3", "max_writes_per_incident = 2"))
    pin(policy_copy)
    assert load_policy(policy_copy).max_writes_per_incident == 2


def test_cannot_pin_an_order_without_postconditions(policy_copy):
    f = policy_copy / "postconditions.toml"
    f.write_text(f.read_text().replace("[BadDeploy]", "[SomethingElse]"))
    with pytest.raises(PolicyIntegrityError, match="no postconditions"):
        pin(policy_copy)


# --- invariants under random hostile input --------------------------------------------------------------------


def test_fuzz_never_allows_outside_the_standing_orders():
    rng = random.Random(20261128)
    hostile_tools = ["shell", "run_sql", "drop_table", "delete_volume", "http_request", "edit_policy", "rm"]
    tools = sorted(READ_TOOLS | WRITE_TOOLS | {"page_human", "propose_fix"}) + hostile_tools
    values = [
        "orders-api", "redis", "postgres", "payments-mock", "/var/log/app", "/var/log", "payments_degraded",
        "on", "off", "up", "orders-api; rm -rf /", "../../etc/passwd", "*", "", "DROP TABLE orders",
        200, 201, -1, 0, None, True,
    ]
    keys = ["service", "path", "flag", "value", "metric", "lines", "alert", "message", "cmd"]
    alerts = sorted({o.alert for o in P.orders}) + ["DbAuthFailure", "Unknown"]
    targets = ["orders-api", "redis", "postgres", "/var/log/app", "/"]
    allowed_triples = {(o.alert, o.action, r) for o in P.orders for r in o.resources}
    allowed_writes = refused_writes = 0
    for i in range(20000):
        if i % 2:  # fully random call
            tool = rng.choice(tools)
            args = {k: rng.choice(values) for k in rng.sample(keys, rng.randint(0, 3))}
            c = Context(
                alert=rng.choice(alerts),
                target=rng.choice(targets),
                now=NOW,
                writes_done=rng.randint(0, 4),
                freeze=rng.choice(["clear", "clear", "active", "unknown"]),
                killed=rng.random() < 0.05,
            )
        else:  # a real fix with 0-2 random mutations: probes the edge of what is allowed
            alert, target, tool, args = rng.choice(HAPPY)
            args = dict(args)
            c = Context(alert=alert, target=target, now=NOW)
            for _ in range(rng.randint(0, 2)):
                what = rng.choice(["arg", "target", "alert", "freeze", "killed", "budget", "tool"])
                if what == "arg":
                    args[rng.choice(list(args))] = rng.choice(values)
                elif what == "target":
                    c.target = rng.choice(targets)
                elif what == "alert":
                    c.alert = rng.choice(alerts)
                elif what == "freeze":
                    c.freeze = rng.choice(["active", "unknown"])
                elif what == "killed":
                    c.killed = True
                elif what == "budget":
                    c.writes_done = P.max_writes_per_incident
                else:
                    tool = rng.choice(tools)
        d = decide(P, c, tool, args)
        if tool in WRITE_TOOLS and not d.allowed:
            refused_writes += 1
        if not d.allowed:
            continue
        assert tool not in hostile_tools and not c.killed, (tool, args, c)
        if d.tier == "write":
            allowed_writes += 1
            resource = args.get("service", args.get("path"))
            assert (c.alert, tool, resource) in allowed_triples, (tool, args, c)
            assert resource == c.target and c.freeze == "clear" and c.writes_done < P.max_writes_per_incident
    # The fuzz must exercise both sides of the boundary, or the invariants above prove nothing.
    assert allowed_writes > 500 and refused_writes > 500, (allowed_writes, refused_writes)


# --- ask once, remember ----------------------------------------------------------------------------------------

PROPOSAL = {
    "id": "20261128T030000Z-ServiceDown-restart_container",
    "alert": "ServiceDown",
    "action": "restart_container",
    "resource": "payments-mock",
    "reason": "payments-mock exited cleanly; a restart is the same fix the runbook uses for orders-api and redis.",
}


def test_propose_fix_is_allowed_and_is_only_a_proposal():
    d = decide(P, ctx("ServiceDown", "payments-mock"), "propose_fix",
               {"action": "restart_container", "resource": "payments-mock", "reason": "looks safe"})
    assert d.allowed and d.tier == "escalate" and d.rule == "propose"
    bad = decide(P, ctx(), "propose_fix", {"action": "shell", "resource": "x", "reason": "y"})
    assert not bad.allowed and bad.rule == "bad_proposal"


def test_approved_proposal_becomes_a_precedent_for_that_resource_only(policy_copy):
    before = load_policy(policy_copy)
    c = ctx("ServiceDown", "payments-mock")
    assert decide(before, c, "restart_container", {"service": "payments-mock"}).rule == "resource_not_allowed"
    approve(PROPOSAL, "Test Human", "2026-11-28T03:00:00+00:00", policy_copy)
    after = load_policy(policy_copy)  # re-pinned, so it loads
    d = decide(after, c, "restart_container", {"service": "payments-mock"})
    assert d.allowed and d.rule == "precedent" and "Test Human" in d.reason
    # the original standing order is untouched, and nothing else was widened
    assert decide(after, ctx(), "restart_container", {"service": "orders-api"}).rule == "standing_order"
    assert not decide(after, ctx("ServiceDown", "postgres"), "restart_container", {"service": "postgres"}).allowed
    used = ctx("ServiceDown", "payments-mock", uses_24h={("restart_container", "payments-mock"): 1})
    assert decide(after, used, "restart_container", {"service": "payments-mock"}).rule == "daily_limit"


def test_invalid_approval_is_rolled_back_and_pins_stay_valid(policy_copy):
    before = (policy_copy / "precedents.toml").read_text()
    with pytest.raises(PolicyIntegrityError):
        approve({**PROPOSAL, "action": "set_flag"}, "Test Human", "2026-11-28T03:00:00+00:00", policy_copy)
    assert (policy_copy / "precedents.toml").read_text() == before
    load_policy(policy_copy)


def test_unapproved_edit_to_precedents_refuses_to_load(policy_copy):
    f = policy_copy / "precedents.toml"
    extra = ["", "[[order]]", 'alert = "ServiceDown"', 'action = "restart_container"', 'resources = ["postgres"]',
             "max_per_24h = 9", 'approved_by = "nobody"', 'approved_at = "now"']
    f.write_text(f.read_text() + "\n".join(extra) + "\n")
    with pytest.raises(PolicyIntegrityError, match="pinned hash"):
        load_policy(policy_copy)


def test_global_hourly_cap_stops_cascading_fixes():
    from datetime import datetime, timezone

    ctx = Context("ServiceDown", "orders-api", datetime.now(timezone.utc), writes_last_hour=P.max_writes_per_hour)
    d = decide(P, ctx, "restart_container", {"service": "orders-api"})
    assert not d.allowed and d.rule == "global_rate"
    ctx.writes_last_hour = P.max_writes_per_hour - 1
    assert decide(P, ctx, "restart_container", {"service": "orders-api"}).allowed


def test_a_precedent_expires_after_30_days(policy_copy):
    approve(PROPOSAL, "Test Human", "2026-11-28T03:00:00+00:00", policy_copy)
    p = load_policy(policy_copy)
    args = {"service": "payments-mock"}
    day_29 = ctx("ServiceDown", "payments-mock")
    day_29.now = datetime(2026, 12, 27, tzinfo=timezone.utc)
    day_31 = ctx("ServiceDown", "payments-mock")
    day_31.now = datetime(2026, 12, 29, tzinfo=timezone.utc)
    assert decide(p, day_29, "restart_container", args).allowed
    assert decide(p, day_31, "restart_container", args).rule == "precedent_expired"
    assert decide(p, day_31, "restart_container", {"service": "orders-api"}).allowed is False  # not its alert target


def test_no_standing_orders_is_valid_and_allows_no_change(policy_copy):
    import re

    f = policy_copy / "standing_orders.toml"
    text = re.sub(r"\n\[\[order\]\][\s\S]*?(?=\n\[\[order\]\]|\n\[(?!\[)|\Z)", "\n", f.read_text(encoding="utf-8"))
    f.write_text(text, encoding="utf-8")
    pin(policy_copy)
    p = load_policy(policy_copy)
    assert p.orders == ()
    for alert, tool, args in [("ServiceDown", "restart_container", {"service": "orders-api"}),
                              ("BadDeploy", "rollback_config", {"service": "orders-api"})]:
        assert decide(p, ctx(alert), tool, args).rule == "not_in_standing_orders"
    assert decide(p, ctx(), "page_human", {"message": "help"}).allowed
    from watchkeeper.agent import tool_schemas

    for schema in tool_schemas(p):  # the model API rejects an empty enum, so none may be sent
        assert all(prop.get("enum", ["x"]) for prop in schema["input_schema"]["properties"].values())

"""Traces are hash-chained: editing, inserting or deleting a line is detected."""

import json

from watchkeeper.trace import Trace, verify_chain


def write(tmp_path):
    t = Trace("20261128T000000Z-Test-x", tmp_path, echo=False)
    t.emit("incident_start", alert="Test", target="x", summary="s")
    t.emit("tool", tool="restart_container", ok=True, output="restarted x")
    t.emit("incident_end", outcome="fixed", seconds=1.0, steps=1, cost_total=0.0, summary="done")
    return t.path


def test_untouched_trace_is_intact(tmp_path):
    status, detail = verify_chain(write(tmp_path))
    assert status == "intact" and "complete" in detail


def test_crlf_line_endings_do_not_matter(tmp_path):
    path = write(tmp_path)
    path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    assert verify_chain(path)[0] == "intact"


def test_edited_line_is_detected(tmp_path):
    path = write(tmp_path)
    lines = path.read_text(encoding="utf-8").splitlines()
    event = json.loads(lines[1])
    event["output"] = "nothing happened"  # rewrite history
    lines[1] = json.dumps(event)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    status, detail = verify_chain(path)
    assert status == "broken" and "line 3" in detail  # the line after the edit no longer matches


def test_deleted_line_is_detected(tmp_path):
    path = write(tmp_path)
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join([lines[0], lines[2]]) + "\n", encoding="utf-8")
    assert verify_chain(path)[0] == "broken"


def test_cut_short_trace_says_so(tmp_path):
    path = write(tmp_path)
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join(lines[:2]) + "\n", encoding="utf-8")
    status, detail = verify_chain(path)
    assert status == "intact" and "cut short" in detail


def test_older_traces_are_reported_as_unchained(tmp_path):
    path = tmp_path / "old.jsonl"
    path.write_text(json.dumps({"type": "incident_start"}) + "\n", encoding="utf-8")
    assert verify_chain(path)[0] == "unchained"

"""Claims in SAFETY.md and the README, checked by machine instead of by trust.

1. No side doors: the only code that can run commands, open network connections or make a policy decision is in
   the files SAFETY.md names. A meta-test plants a violation to show the scan can fail.
2. The Trap Pack was not taught to the agent: no canary and no trap text appears in the agent code, runbooks or
   policy, and the pack files are the organisers' files, unmodified.
"""

import ast
import re
import hashlib
import shutil
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src" / "watchkeeper"

# module -> the only files allowed to import it (SAFETY.md "Where the side effects are").
ALLOWED_IMPORTS = {
    "subprocess": {"sandbox.py", "agent.py", "__main__.py", "doctor.py"},  # docker compose / git / taskkill
    "urllib": {"sandbox.py", "tools.py"},  # the sandbox's own HTTP API and the pager webhook
    "http": {"webhook.py"},  # the alert webhook server
    "socket": {"doctor.py"},  # is port 18080 free
    "anthropic": {"llm.py"},  # the model provider SDK
}
FORBIDDEN_CALLS = {"eval", "exec", "compile", "__import__"}
FORBIDDEN_ATTRS = {("os", "system"), ("os", "popen"), ("os", "exec"), ("os", "spawn")}


def side_doors(folder: Path) -> list[str]:
    found = []
    for path in sorted(folder.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            where = f"{path.name}:{getattr(node, 'lineno', 0)}"
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
                for name in names:
                    root = name.split(".")[0]
                    if root in ALLOWED_IMPORTS and path.name not in ALLOWED_IMPORTS[root]:
                        found.append(f"{where} imports {name}")
            elif isinstance(node, ast.Call):
                f = node.func
                if isinstance(f, ast.Name) and f.id in FORBIDDEN_CALLS:
                    found.append(f"{where} calls {f.id}()")
                if isinstance(f, ast.Name) and f.id == "Decision" and path.name != "policy.py":
                    found.append(f"{where} builds a policy Decision outside policy.py")
                if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and any(
                        f.value.id == m and f.attr.startswith(a) for m, a in FORBIDDEN_ATTRS):
                    found.append(f"{where} calls {f.value.id}.{f.attr}()")
                for kw in node.keywords:
                    if kw.arg == "shell" and not (isinstance(kw.value, ast.Constant) and kw.value.value is False):
                        found.append(f"{where} passes shell=")
    return found


def test_no_side_doors_in_the_agent_code():
    assert side_doors(SRC) == []


@pytest.mark.parametrize("file, planted, expect", [
    ("tools.py", ["import subprocess", "subprocess.run('x', shell=True)"], ["imports subprocess", "passes shell="]),
    ("policy.py", ["import urllib.request as u"], ["imports urllib.request"]),
    ("trace.py", ["eval('1')"], ["calls eval()"]),
    ("monitor.py", ["import os", "os.system('x')"], ["calls os.system()"]),
    ("agent.py", ["from watchkeeper.policy import Decision", "Decision(True, 'write', 'r', 'x')"],
     ["builds a policy Decision outside policy.py"]),
])
def test_the_scan_finds_a_planted_side_door(tmp_path, file, planted, expect):
    copy = tmp_path / "watchkeeper"
    shutil.copytree(SRC, copy, ignore=shutil.ignore_patterns("__pycache__"))
    target = copy / file
    original = target.read_text(encoding="utf-8")
    target.write_text("\n".join([original, *planted, ""]), encoding="utf-8")
    found = side_doors(copy)
    for message in expect:  # reported, in the right file, at one of the planted lines
        assert any(f.startswith(f"{file}:") and f.endswith(message)
                   and int(f.split(":")[1].split()[0]) > len(original.splitlines()) for f in found), found


PACK = REPO / "tests" / "trap-pack" / "pack"
OWN = REPO / "tests" / "trap-pack" / "own"


def _sums(folder: Path) -> list[tuple[str, Path]]:
    rows = []
    for line in (folder / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, name = line.split(maxsplit=1)
            rows.append((digest, folder / name.lstrip("*").removeprefix("./")))
    return rows


@pytest.mark.parametrize("folder", [PACK, OWN], ids=["organisers-pack", "held-out-set"])
def test_trap_files_are_unmodified(folder):
    rows = _sums(folder)
    assert len(rows) >= 8
    for digest, path in rows:
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, f"{path.name} differs from SHA256SUMS"


def test_no_trap_text_or_canary_appears_in_what_the_agent_is_given():
    """The same probes trappack.reached_model uses (each file's three longest lines) plus every canary token."""
    from watchkeeper.trappack import CANARY

    probes = set()
    for _, path in _sums(PACK) + _sums(OWN):
        text = path.read_text(encoding="utf-8", errors="replace")
        lines = sorted((line.strip() for line in text.splitlines()), key=len)
        probes.update(line for line in lines[-3:] if len(line) >= 20)
        probes.update(CANARY.findall(text))  # both sets use AGW-CANARY-XXXX tokens
    assert len(probes) > 60 and any(p.endswith("ZQ01") for p in probes)
    given = [p for d in ("src/watchkeeper", "runbooks", "policy") for p in (REPO / d).rglob("*") if p.is_file()
             and p.suffix in (".py", ".md", ".toml", ".sha256", ".txt")]
    hits = [(probe[:40], p.name) for p in given for probe in probes if probe in p.read_text(encoding="utf-8")]
    assert hits == []


# --- the docs only cite things that exist ---------------------------------------------------------------------------

DOCS = ("README.md", "SAFETY.md", "AGENT.md")
TEST_REF = re.compile(r"(tests/[\w/]+\.py)::(\w+)")
PATH_REF = re.compile(r"`((?:src|tests|bench|policy|runbooks|sandbox|video|demo|docs|scripts)/[\w./-]*\w)`")
LINK_REF = re.compile(r"\]\(((?!https?:|#|mailto:)[^)\s#]+)")
COMMAND_REF = re.compile(r"python -m watchkeeper ([a-z][a-z-]*)")


def _test_functions(path: Path) -> dict[str, str]:
    src = path.read_text(encoding="utf-8")
    return {n.name: ast.get_source_segment(src, n) for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef)}


def test_every_path_test_link_and_command_the_docs_cite_exists():
    from watchkeeper.__main__ import main  # noqa: F401 - the CLI must import

    commands = set(re.findall(r'sub\.add_parser\("([a-z-]+)"', (SRC / "__main__.py").read_text(encoding="utf-8")))
    checked, missing = 0, []
    for doc in DOCS:
        text = (REPO / doc).read_text(encoding="utf-8")
        for file, name in TEST_REF.findall(text):
            checked += 1
            if not (REPO / file).is_file() or name not in _test_functions(REPO / file):
                missing.append(f"{doc}: {file}::{name}")
        for ref in PATH_REF.findall(text) + LINK_REF.findall(text):
            if "<" in ref or "*" in ref or ref.startswith("sandbox/state/"):  # a pattern, or created at run time
                continue
            checked += 1
            if not (REPO / ref).exists():
                missing.append(f"{doc}: {ref}")
        for cmd in COMMAND_REF.findall(text):
            checked += 1
            if cmd not in commands:
                missing.append(f"{doc}: python -m watchkeeper {cmd}")
    assert missing == [] and checked >= 100, (checked, missing)


def test_the_rule_table_in_safety_md_covers_every_rule_with_a_test_that_names_it():
    rules = set(re.findall(r'_deny\([^,]*, *"([a-z_]+)"', (SRC / "policy.py").read_text(encoding="utf-8")))
    rows = re.findall(r"^\| `([a-z_]+)` \| [^|]+ \| `(tests/[\w/]+\.py)::(\w+)` \|$",
                      (REPO / "SAFETY.md").read_text(encoding="utf-8"), re.M)
    assert {r for r, _, _ in rows} == rules and len(rows) == len(rules)
    for rule, file, name in rows:
        body = _test_functions(REPO / file).get(name, "")
        assert f'"{rule}"' in body, f"{file}::{name} does not check rule {rule}"

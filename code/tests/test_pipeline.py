from __future__ import annotations

import json
import os
import shutil
import subprocess
import textwrap

import pytest

from qlscout import config, diff as diffmod
from qlscout.evidence import NONE, Tensor
from qlscout.model import Atom, Case
from qlscout.search import judge
from qlscout import space as spacemod

CODEQL = config.default_codeql()
HAVE_CODEQL = bool(shutil.which(CODEQL) or os.path.isfile(CODEQL))


# ------------------------------------------------------------------ pure unit tests
def test_diff_lines_and_anchors():
    d = textwrap.dedent("""\
        diff --git a/a.py b/a.py
        --- a/a.py
        +++ b/a.py
        @@ -1,3 +1,4 @@
         x = 1
        +check(x)
         y = 2
        -z = 3
        +z = 4
        """)
    (f,) = diffmod.parse(d)
    assert f.added == {2, 4} and f.removed == {3}
    assert 1 in f.lines("old")  # insertion anchored on the preceding old line
    assert "changedLine" in diffmod.ql_changed_lines([f], "new")


def _tensor(rows_by_slice):
    t = Tensor()
    for (side, bid), rows in rows_by_slice.items():
        t.add_run(side, "T0", [bid], ["s1", "s2"], ["k1", "k2"], rows)
    return t


def test_union_and_constraints():
    # s1->k1 touches the changed code on P-; the barrier b removes it on P+ but not on P-
    t = _tensor({
        ("old", NONE): [[NONE, "s1", "k1", "a:1", "b:9", "true"], [NONE, "s2", "k2", "a:2", "c:3", "false"]],
        ("old", "b"): [["b", "s1", "k1", "a:1", "b:9", "true"], ["b", "s2", "k2", "a:2", "c:3", "false"]],
        ("new", NONE): [[NONE, "s1", "k1", "a:1", "b:9", "true"]],
        ("new", "b"): [],
    })
    v = judge(t, "T0", ["s1"], ["k1"], "b", fp_budget=5)
    assert v["ok"] and v["H4"] and v["H5"]
    # union of atoms = union of paths (Proposition 1)
    assert judge(t, "T0", ["s1", "s2"], ["k1", "k2"], "b", 5)["alerts_old"] == 2
    # without the barrier the fixed version still alerts: H3 fails
    assert not judge(t, "T0", ["s1"], ["k1"], None, 5)["H3"]
    # S1 is downward closed: a tighter alert budget rejects the wider hypothesis only
    assert judge(t, "T0", ["s1"], ["k1"], "b", 1)["ok"]
    assert not judge(t, "T0", ["s1", "s2"], ["k1", "k2"], "b", 1)["ok"]


def test_barrier_cutting_vulnerable_flow_fails_h5():
    t = _tensor({
        ("old", NONE): [[NONE, "s1", "k1", "a:1", "b:9", "true"]],
        ("old", "weak"): [],
        ("new", NONE): [[NONE, "s1", "k1", "a:1", "b:9", "true"]],
        ("new", "weak"): [],
    })
    assert not judge(t, "T0", ["s1"], ["k1"], "weak", 5)["H5"]


def test_relaxation_reaches_minimal_element():
    """Greedy single-op removal stops at a minimal feasible set (Proposition 3), on a synthetic convex oracle."""
    full = ["canonical", "startsWith", "length", "toString"]
    must = {"canonical"}  # H5 holds iff the op set still contains `canonical` (upward closed)

    def feasible(ops):
        return must <= set(ops)  # H3 holds for every subset of `full` here (downward closed)

    a = Atom("bar", "check", {"mode": "call", "ops": full, "consts": [], "branch": None})
    frontier, minimal = [a], []
    while frontier:
        nxt = []
        for b in frontier:
            ok_nb = [n for n in spacemod.relax_neighbors(b) if feasible(n.params["ops"])]
            if not ok_nb:
                minimal.append(tuple(b.params["ops"]))
            nxt += ok_nb
        frontier = nxt
    assert set(minimal) == {("canonical",)}


def test_params_override():
    from qlscout.params import SearchParams

    p = SearchParams.load(overrides=["budget=7", 't_levels=["T0"]', "relax=false"])
    assert p.budget == 7 and p.t_levels == ["T0"] and p.relax is False
    with pytest.raises(KeyError):
        p.set("nope=1")


def test_atom_ids_are_canonical():
    a = Atom("bar", "check", {"ops": ["x"], "mode": "call", "consts": [], "branch": None})
    b = Atom("bar", "check", {"mode": "call", "branch": None, "consts": [], "ops": ["x"]})
    assert a.id == b.id


def test_no_vietnamese_or_cve_names_in_code():
    """Guard rails: code is English and contains no CVE-specific branches."""
    import re

    root = os.path.join(config.PKG)
    for dp, _, fs in os.walk(root):
        if any(x in dp for x in ("cases", "experiments", "__pycache__")):  # case lists and experiment data name CVEs
            continue
        for f in fs:
            if f.endswith((".py", ".json")):
                text = open(os.path.join(dp, f), encoding="utf-8").read()
                assert not re.search(r"[À-ỹ]", text), f"non-English text in {f}"
                assert not re.search(r"CVE-\d{4}-\d+", text), f"CVE id hard-coded in {f}"


# ------------------------------------------------------------------ end-to-end on toy repos
PY_BUGGY = textwrap.dedent('''\
    import os
    from flask import Flask, request

    app = Flask(__name__)
    BASE = "/srv/files"


    def read(name):
        path = os.path.join(BASE, name)
        with open(path) as f:
            return f.read()


    @app.route("/get")
    def get():
        return read(request.args.get("name"))
    ''')

PY_FIXED = PY_BUGGY.replace('''    path = os.path.join(BASE, name)
''', '''    path = os.path.join(BASE, name)
    ensure_inside(path)
''').replace('''def read(name):''', '''def ensure_inside(p):
    if not os.path.realpath(p).startswith(BASE):
        raise ValueError("outside base directory")


def read(name):''')

JAVA_BUGGY = textwrap.dedent('''\
    package demo;

    import java.io.File;
    import java.io.FileInputStream;
    import java.io.IOException;
    import java.io.InputStream;
    import javax.servlet.http.HttpServletRequest;

    public class Files {
      private final File base = new File("/srv");

      public InputStream open(HttpServletRequest req) throws IOException {
        String name = req.getParameter("name");
        File f = new File(base, name);
        return new FileInputStream(f);
      }
    }
    ''')

JAVA_FIXED = JAVA_BUGGY.replace('''    File f = new File(base, name);
''', '''    File f = new File(base, name);
    if (!f.getCanonicalPath().startsWith(base.getCanonicalPath())) {
      throw new IOException("outside base");
    }
''')

# minimal stubs with the real type hierarchy (the MaD source model is on ServletRequest.getParameter)
SERVLET_STUB = textwrap.dedent('''\
    package javax.servlet.http;
    public interface HttpServletRequest extends javax.servlet.ServletRequest { }
    ''')
SERVLET_REQUEST_STUB = textwrap.dedent('''\
    package javax.servlet;
    public interface ServletRequest { String getParameter(String name); }
    ''')


def _git_repo(tmp, files_buggy, files_fixed):
    repo = os.path.join(tmp, "repo")
    os.makedirs(repo)
    run = lambda *a: subprocess.run(["git", "-C", repo, *a], check=True, capture_output=True)  # noqa: E731
    run("init", "-q")
    run("config", "user.email", "t@example.com")
    run("config", "user.name", "t")
    for rel, text in files_buggy.items():
        os.makedirs(os.path.dirname(os.path.join(repo, rel)) or repo, exist_ok=True)
        open(os.path.join(repo, rel), "w").write(text)
    run("add", "-A")
    run("commit", "-qm", "buggy")
    for rel, text in files_fixed.items():
        open(os.path.join(repo, rel), "w").write(text)
    run("commit", "-qam", "fix")
    sha = subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    return repo, sha


def _run_toy(tmp_path, monkeypatch, lang, buggy, fixed, cwe):
    from qlscout import prepare as prep
    from qlscout.codeql import CodeQL
    from qlscout.search import run_case

    monkeypatch.setattr(config, "WORK", str(tmp_path / "work"))
    repo, sha = _git_repo(str(tmp_path), buggy, fixed)
    case = Case(cve="TOY-" + lang, lang=lang, repo="file://" + repo, fix_commits=[sha], cwe=cwe)
    monkeypatch.setattr(prep, "repo_dir", lambda c: repo)
    cq = CodeQL(CODEQL, str(tmp_path / "cache"), threads=int(os.environ.get("QLSCOUT_TEST_THREADS", "0")))
    prep.prepare(case, cq)
    from qlscout.params import SearchParams

    params = SearchParams.load(overrides=["llm=false", "budget=40", "resume=false"])
    return run_case(case, cq, params)


@pytest.mark.skipif(not HAVE_CODEQL, reason="CodeQL CLI not available")
def test_toy_python_end_to_end(tmp_path, monkeypatch):
    res = _run_toy(tmp_path, monkeypatch, "python", {"app/server.py": PY_BUGGY}, {"app/server.py": PY_FIXED}, "CWE-22")
    assert res["status"] == "accepted", json.dumps(res, indent=1, default=str)[:3000]
    sol = res["solution"]
    assert sol["b"] and ("realpath" in sol["b"] or "startswith" in sol["b"])
    assert sol["verified"]["H6"]


@pytest.mark.skipif(not HAVE_CODEQL, reason="CodeQL CLI not available")
def test_toy_java_end_to_end(tmp_path, monkeypatch):
    res = _run_toy(tmp_path, monkeypatch, "java",
                   {"src/main/java/demo/Files.java": JAVA_BUGGY, "src/main/java/javax/servlet/http/HttpServletRequest.java": SERVLET_STUB,
                    "src/main/java/javax/servlet/ServletRequest.java": SERVLET_REQUEST_STUB},
                   {"src/main/java/demo/Files.java": JAVA_FIXED}, "CWE-22")
    assert res["status"] == "accepted", json.dumps(res, indent=1, default=str)[:3000]
    b = res["solution"]["b"] or ""
    assert "getCanonicalPath" in b or "startsWith" in b
    assert PY_FIXED != PY_BUGGY and JAVA_FIXED != JAVA_BUGGY


# ------------------------------------------------------------------ structured answers, retry with feedback
def _fake_llm(monkeypatch, replies):
    """Script the endpoint: each reply is a list of (tool name, args) calls or a plain text string."""
    from qlscout.agents import llm

    sent = []

    def post(cfg, payload):
        sent.append(payload)
        r = replies.pop(0)
        if isinstance(r, str):
            return {"choices": [{"message": {"role": "assistant", "content": r}}]}
        calls = [{"id": f"c{len(sent)}{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}}
                 for i, (n, a) in enumerate(r)]
        return {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": calls}}]}

    monkeypatch.setattr(llm, "_post", post)
    return sent


def test_agent_retries_with_validation_feedback(monkeypatch):
    from qlscout.agents.llm import LLMConfig, run_agent

    sent = _fake_llm(monkeypatch, [[("look", {})], [("submit_answer", {"x": 1})], [("submit_answer", {"x": 2})]])
    out = run_agent(LLMConfig("u", "m", "k"), "sys", "user", [{"name": "look", "parameters": {}}],
                    lambda n, a: {"ok": True}, max_steps=4, output_schema={"type": "object"},
                    validate=lambda a: [] if a["x"] == 2 else ["x must be 2"])
    assert out["answer"] == {"x": 2} and out["errors"] == [] and out["attempts"] == 2
    assert out["feedback"] == [["x must be 2"]]
    fed_back = [m for m in sent[2]["messages"] if m["role"] == "tool"][-1]
    assert "x must be 2" in fed_back["content"]
    assert any(t["function"]["name"] == "submit_answer" for t in sent[0]["tools"])


def test_agent_gives_up_after_retries_and_accepts_text_json(monkeypatch):
    from qlscout.agents.llm import LLMConfig, run_agent

    _fake_llm(monkeypatch, ["not json", '{"x": 1}', [("submit_answer", {"x": 3})]])
    out = run_agent(LLMConfig("u", "m", "k"), "s", "u", [], lambda n, a: None, max_steps=0, max_retries=2,
                    validate=lambda a: ["bad"])
    assert out["answer"] == {"x": 3} and out["errors"] == ["bad"] and out["attempts"] == 3


def test_grounding_by_id_or_unique_name():
    from types import SimpleNamespace

    from qlscout.agents.roles import ground_all

    rows = [["a.b.Repo.run", "repo", 2, 3], ["java.io.File.<init>", "external", 2, 9], ["x.Util.run", "repo", 1, 1]]
    ctx = SimpleNamespace(facts={"old": {"callables": rows, "calls": []}})
    items = [{"callable_id": "java.io.File.<init>", "side": "old", "role": "sink", "arg": 0},
             {"callable_id": 0, "side": "old", "role": "source_param", "arg": 1},
             {"callable_id": "nope.Repo.run", "side": "old", "role": "source"},
             {"callable_id": 1, "side": "old", "role": "sink", "arg": 7}]
    atoms, errs = ground_all(ctx, items, "llm:test")
    assert [a.form for a in atoms] == ["api_arg", "param_of"]
    assert len(errs) == 2 and "atoms[2]" in errs[0] and "similar" in errs[0] and "atoms[3]" in errs[1]


PY_VALIDATOR_BUGGY = textwrap.dedent('''\
    import os
    from flask import Flask, request

    app = Flask(__name__)
    BASE = "/srv/files"


    def check_path(path):
        return path


    @app.route("/read")
    def read():
        name = request.args.get("name")
        path = os.path.join(BASE, name)
        check_path(path)
        with open(path) as f:
            return f.read()
    ''')

PY_VALIDATOR_FIXED = PY_VALIDATOR_BUGGY.replace(
    "def check_path(path):\n    return path\n",
    "def check_path(path):\n    if not os.path.realpath(path).startswith(BASE):\n        raise ValueError(\"outside base\")\n    return path\n")


@pytest.mark.skipif(not HAVE_CODEQL, reason="CodeQL CLI not available")
def test_toy_python_validator_body_end_to_end(tmp_path, monkeypatch):
    """The fix changes only a validator's body; the flow reaches a CALL of it, never its body.

    Without an LLM, the search must exhaust level 1, open level 2 (checks at calls of changed callables) and
    level 3 (touch by argument) on its own: completeness of the frontier generator (Theorem 2).
    """
    res = _run_toy(tmp_path, monkeypatch, "python", {"app/server.py": PY_VALIDATOR_BUGGY},
                   {"app/server.py": PY_VALIDATOR_FIXED}, "CWE-22")
    assert res["status"] == "accepted", json.dumps({k: res.get(k) for k in ("summary", "residuals_open", "levels")}, indent=1, default=str)
    sol = res["solution"]
    assert sol["chi"] == "arg" and sol["b"] and ("realpath" in sol["b"] or "startswith" in sol["b"])
    assert res["levels"]["level"] == 3

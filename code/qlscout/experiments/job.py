from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tarfile
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

OUT = os.environ.get("QLSCOUT_OUT", os.path.join(os.getcwd(), "work", "jobs", "out"))
INPUTS = os.environ.get("QLSCOUT_INPUTS", os.path.join(os.getcwd(), "work", "jobs", "in"))
OUTPUT_LIMIT = int(os.environ.get("QLSCOUT_OUTPUT_LIMIT_GB", "18")) * 1024 ** 3


def _log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def _du(path: str) -> int:
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


def _tar(src: str, dst: str) -> None:
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst + ".tmp"
    with tarfile.open(tmp, "w:gz", compresslevel=3) as tf:
        tf.add(src, arcname=os.path.basename(src.rstrip("/")))
    os.replace(tmp, dst)


def _untar(src: str, parent: str) -> None:
    os.makedirs(parent, exist_ok=True)
    with tarfile.open(src) as tf:
        tf.extractall(parent, filter="data")


class Job:
    def __init__(self, spec: dict):
        self.spec = spec
        self.t0 = time.time()
        self.deadline = self.t0 + float(spec.get("deadline_h", 11.0)) * 3600
        self.threads = int(spec.get("threads", 2))
        self.workers = int(spec.get("workers", 2))
        self.ram = int(spec.get("ram_mb", 12000))  # per CodeQL process; 2 workers on a 30 GB machine
        os.environ["QLSCOUT_RAM"] = str(self.ram)
        self.done: list = []
        import threading

        self._facts_lock = threading.Lock()  # one facts pre-step at a time per kernel (RAM)

    # ------------------------------------------------------------ helpers
    def time_left(self) -> float:
        return self.deadline - time.time()

    def cases(self) -> dict:
        from ..cli import load_cases

        files = sorted({f for f, _ in self.spec["cases"]})
        allc = {c.cve: c for c in load_cases(files)}
        return {cve: allc[cve] for _, cve in self.spec["cases"]}

    def save_done(self) -> None:
        json.dump({"job": self.spec["id"], "units": self.done, "seconds": round(time.time() - self.t0)},
                  open(os.path.join(OUT, "done.json"), "w"), indent=1)

    # ------------------------------------------------------------ stage A
    def run_db(self) -> None:
        from .. import config, facts as factsmod
        from ..codeql import CodeQL
        from ..lang import get as get_adapter
        from ..prepare import export_tree, load_deltas, prepare, repo_dir, tree_dir
        from . import baselines, gt

        facts_cache = os.path.join(config.WORK, "_cache_facts")
        manifest = {"job": self.spec["id"], "cases": {}}

        from ..codeql import QueryTimeout
        from ..params import SearchParams

        facts_timeout = SearchParams.load().facts_timeout  # the same limit RGX applies: no point waiting longer here

        def one(case):
            unit = {"cve": case.cve, "kind": "db"}
            if not [c for c in case.fix_commits if c]:
                unit["status"] = "no-commit"  # the benchmark lists no fix commit: no method can be run on it
                return unit
            if self.time_left() < 1800:
                unit["status"] = "deferred"
                return unit
            t = time.time()
            try:
                cq = CodeQL(config.default_codeql(), facts_cache, threads=self.threads, ram=self.ram)
                cq.timeout = 3 * 3600  # database creation
                meta = prepare(case, cq, build=True)
                deltas = load_deltas(case.cve)
                ad = get_adapter(case.lang)
                dbs = {"old": meta["db_old"], "new": meta["db_new"]}
                cq.timeout = facts_timeout
                if deltas:
                    for side in ("old", "new"):
                        try:
                            factsmod.run_facts(case.cve, side, dbs[side], deltas, ad, cq)
                        except QueryTimeout:
                            unit["facts_timeout"] = True  # RGX will refuse this case with reason `cost` (M23)
                            break
                gt.ensure_structure(case, self.threads)
                for bid in self.spec.get("baselines", []):
                    try:
                        baselines.run(bid, case, threads=self.threads)
                        self._score_baseline(case, bid.lower())
                    except Exception as e:  # noqa: BLE001
                        unit.setdefault("errors", []).append(f"{bid}: {e}"[:400])
                self._calibrate(case)
                unit["db_sec"] = round(time.time() - t)
                # archive: cold databases, source trees
                arch = {}
                for side, db in dbs.items():
                    subprocess.run([config.default_codeql(), "database", "cleanup", "--cache-cleanup=clear", db],
                                   capture_output=True, timeout=1800)
                    for junk in ("results", "log"):
                        shutil.rmtree(os.path.join(db, junk), ignore_errors=True)
                    if _du(OUT) > OUTPUT_LIMIT:
                        raise RuntimeError("output limit reached; case deferred to another shard")
                    rel = os.path.relpath(db, config.WORK)
                    _tar(db, os.path.join(OUT, "archive", rel + ".tar.gz"))
                    arch[f"db_{side}"] = rel + ".tar.gz"
                    sha = meta[side]
                    td = tree_dir(case, sha)
                    if not os.path.isdir(td):
                        export_tree(repo_dir(case), sha, case.slug)
                    trel = os.path.relpath(td, config.WORK)
                    if not os.path.isfile(os.path.join(OUT, "archive", trel + ".tar.gz")):
                        _tar(td, os.path.join(OUT, "archive", trel + ".tar.gz"))
                    arch[f"tree_{side}"] = trel + ".tar.gz"
                    shutil.rmtree(db, ignore_errors=True)
                self._export_case(case.cve)
                unit.update({"status": "ok", "files": meta["files"], "archive": arch,
                             "db_mb": {s: round(os.path.getsize(os.path.join(OUT, "archive", arch[f"db_{s}"])) / 2**20)
                                       for s in ("old", "new")}})
            except Exception as e:  # noqa: BLE001
                unit.update({"status": "error", "error": str(e)[-1500:]})
                traceback.print_exc()
                if "output limit" in str(e):
                    unit["status"] = "deferred"
            unit["sec"] = round(time.time() - t)
            _log(f"[{unit['status']}] {case.cve} {unit.get('sec')}s")
            return unit

        import threading
        from concurrent.futures import as_completed

        lock = threading.Lock()

        def record(u):
            with lock:
                self.done.append(u)
                manifest["cases"][u["cve"]] = u
                self.save_done()
                json.dump(manifest, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
                # the facts result cache (keys = query text + fixed database path) is shared by all later jobs;
                # snapshot after every case so that a kernel cut at the session limit still leaves it
                if os.path.isdir(facts_cache):
                    _tar(facts_cache, os.path.join(OUT, "archive", "_cache_facts.tar.gz"))

        # cases of the same repository may share a database path: one worker takes them in sequence
        groups: dict = {}
        for case in self.cases().values():
            groups.setdefault(case.slug, []).append(case)

        def run_group(cases):
            for case in cases:
                record(one(case))

        with ThreadPoolExecutor(self.workers) as ex:
            for f in as_completed([ex.submit(run_group, g) for g in sorted(groups.values(), key=len, reverse=True)]):
                f.result()

    def _export_case(self, cve: str) -> None:
        from .. import config

        src = config.case_dir(cve)
        dst = os.path.join(OUT, "cases", cve)
        shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("packs", "_cache", "*.bqrs", "work"))

    def _score_baseline(self, case, run: str) -> None:
        from .. import config
        from . import gt

        rdir = os.path.join(config.case_dir(case.cve), "runs", run)
        g = os.path.join(rdir, "gt")
        if os.path.isfile(os.path.join(g, "old.sarif")):
            out = gt.score(case, {"old": os.path.join(g, "old.sarif"), "new": os.path.join(g, "new.sarif")})
        else:
            q = os.path.join(rdir, "query", "Query.ql")
            if not os.path.isfile(q):
                return
            out = gt.score(case, gt.run_query_both(case, q, g, self.threads))
        if out is not None:
            json.dump(out, open(os.path.join(rdir, "gt.json"), "w"), indent=1)
        if run == "b1":
            self._score_baseline(case, "b1_all")

    def _calibrate(self, case) -> None:
        """T1-cal: QLCoder's published example query of this CVE, scored with our T1 on our databases."""
        from .. import config
        from . import gt

        qdir = os.environ.get("QLCODER_DIR", "")
        src = os.path.join(qdir, "query-examples-java", f"{case.cve}-query.ql")
        if case.lang != "java" or not os.path.isfile(src):
            return
        rdir = os.path.join(config.case_dir(case.cve), "runs", "qlcoder_example")
        from .baselines import _pack

        q = _pack(os.path.join(rdir, "query"), case, open(src).read(), f"qlc-{case.cve.lower()}")
        out = gt.score(case, gt.run_query_both(case, q, os.path.join(rdir, "gt"), self.threads))
        json.dump({"cve": case.cve, "status": "accepted", "baseline": "QLCoder-example"}, open(os.path.join(rdir, "result.json"), "w"))
        if out is not None:
            json.dump(out, open(os.path.join(rdir, "gt.json"), "w"), indent=1)

    # ------------------------------------------------------------ stages B+
    def restore(self) -> dict:
        """Copy per-case files from the attached stage-A outputs; return cve -> (input dir, manifest entry)."""
        from .. import config

        found = {}
        import glob

        for root in self.spec.get("inputs_root", [INPUTS]):
            # a stage-A output is any directory with cases/<CVE>/prepared.json (exported only for finished cases);
            # the archive paths follow from it, so kernels cut at the session limit (no manifest) still count
            for ppath in sorted(glob.glob(os.path.join(root, "**", "cases", "*", "prepared.json"), recursive=True)):
                sdir = os.path.dirname(os.path.dirname(os.path.dirname(ppath)))
                cve = os.path.basename(os.path.dirname(ppath))
                u = _unit_from_prepared(sdir, cve, json.load(open(ppath)))
                if u:
                    found[cve] = (sdir, u)
            for fc in sorted(glob.glob(os.path.join(root, "**", "archive", "_cache_facts.tar.gz"), recursive=True)):
                _untar(fc, os.path.join(config.WORK, "_seed"))
        for cve, (sdir, _) in found.items():
            dst = config.case_dir(cve)
            if not os.path.isdir(dst):
                shutil.copytree(os.path.join(sdir, "cases", cve), dst)
        return found

    def unpack(self, cve: str, src: tuple) -> None:
        from .. import config

        sdir, u = src
        for side in ("old", "new"):
            rel = u["archive"][f"db_{side}"][: -len(".tar.gz")]
            target = os.path.join(config.WORK, rel)
            shutil.rmtree(target, ignore_errors=True)
            _untar(os.path.join(sdir, "archive", u["archive"][f"db_{side}"]), os.path.dirname(target))
            trel = u["archive"][f"tree_{side}"][: -len(".tar.gz")]
            if not os.path.isdir(os.path.join(config.WORK, trel)):
                _untar(os.path.join(sdir, "archive", u["archive"][f"tree_{side}"]), os.path.dirname(os.path.join(config.WORK, trel)))
        p = os.path.join(config.case_dir(cve), "prepared.json")
        meta = json.load(open(p))
        for side in ("old", "new"):  # same fixed work path in every kernel; rewrite anyway in case it moved
            meta[f"db_{side}"] = os.path.join(config.WORK, u["archive"][f"db_{side}"][: -len(".tar.gz")])
        json.dump(meta, open(p, "w"), indent=2)

    def drop_dbs(self, cve: str, src: tuple) -> None:
        from .. import config

        for side in ("old", "new"):
            shutil.rmtree(os.path.join(config.WORK, src[1]["archive"][f"db_{side}"][: -len(".tar.gz")]), ignore_errors=True)

    def seed_cache(self, run: str) -> str:
        from .. import config

        d = os.path.join(config.WORK, f"_cache_{run}")
        seed = os.path.join(config.WORK, "_seed", "_cache_facts")
        os.makedirs(d, exist_ok=True)
        if os.path.isdir(seed):  # sync: facts entries computed by earlier units of this kernel are shared too
            for f in os.listdir(seed):
                if not os.path.exists(os.path.join(d, f)):
                    shutil.copy2(os.path.join(seed, f), os.path.join(d, f))
        return d

    def ensure_facts(self, case) -> None:
        """Facts of both versions in the shared seed cache, computed once per case and one version at a time (a cut
        stage-A shard left no facts cache; every configuration recomputing them, two JVMs each, ran out of RAM)."""
        from .. import config, facts as factsmod
        from ..codeql import CodeQL, QueryTimeout
        from ..lang import get as get_adapter
        from ..params import SearchParams
        from ..prepare import load_deltas
        from .gt import dbs

        seed = os.path.join(config.WORK, "_seed", "_cache_facts")
        os.makedirs(seed, exist_ok=True)
        deltas = load_deltas(case.cve)
        if not deltas:
            return
        cq = CodeQL(config.default_codeql(), seed, threads=self.threads, ram=max(self.ram, 7000))
        cq.timeout = SearchParams.load().facts_timeout
        ad = get_adapter(case.lang)
        for side, db in dbs(case.cve).items():
            try:
                factsmod.run_facts(case.cve, side, db, deltas, ad, cq)
            except QueryTimeout:
                return  # the run itself will hit the same limit and refuse with reason `cost`
            except Exception as e:  # noqa: BLE001
                _log(f"facts pre-step failed for {case.cve}: {e}"[:300])
                return

    def run_runs(self) -> None:
        from .. import config
        from . import baselines, gt

        cases = self.cases()
        found = self.restore()
        # configuration-major order, so that parallel workers usually hold different cases; units of the same case
        # are serialized by a lock (they unpack the same database path, which must stay fixed for the facts cache)
        if self.spec.get("units"):  # explicit (run, cve) list from the planner
            cfgs = {c["run"]: c for c in self.spec["configs"]}
            units = [(cfgs[r], cve) for r, cve in self.spec["units"] if cve in cases]
        else:
            units = [(cfg, cve) for cfg in self.spec["configs"] for cve in cases]
        import threading

        # one lock per repository: CVEs of the same repository can share a database path (same commit), and
        # unpacking replaces that directory under a parallel unit (missing dbscheme, locked evaluator cache)
        def repo_key(cve):
            if cve not in found:
                return cve
            return os.path.basename(found[cve][1]["archive"]["db_old"]).split("@")[0]

        repo_locks: dict = {}
        locks = {cve: repo_locks.setdefault(repo_key(cve), threading.Lock()) for cve in cases}

        def one(item):
            cfg, cve = item
            unit = {"cve": cve, "run": cfg["run"]}
            if cve not in found:
                unit["status"] = "no-db"
                return unit
            if self.time_left() < float(cfg.get("est_min", 20)) * 60 * 1.5:
                unit["status"] = "deferred"
                return unit
            with locks[cve]:
                return self._unit(cfg, cve, cases[cve], found, unit)

        with ThreadPoolExecutor(self.workers) as ex:
            for u in ex.map(one, units):
                self.done.append(u)
                self.save_done()

    def _unit(self, cfg: dict, cve: str, case, found: dict, unit: dict) -> dict:
        from .. import config
        from . import gt

        if True:
            t = time.time()
            try:
                # a private copy of the databases per unit: cold evaluator cache, no lock contention
                self.unpack(cve, found[cve])
                with self._facts_lock:
                    self.ensure_facts(case)
                env = {**os.environ, **{k: os.path.expandvars(v) for k, v in (cfg.get("env") or {}).items()},
                       "QLSCOUT_CACHE": self.seed_cache(cfg["run"])}
                if cfg.get("baseline"):
                    proc = subprocess.run([sys.executable, "-m", "qlscout.experiments", "baseline", cfg["baseline"],
                                           "--cve", cve, "--threads", str(self.threads)], env=env,
                                          capture_output=True, text=True, timeout=int(cfg.get("timeout_min", 90)) * 60)
                else:
                    args = [sys.executable, "-m", "qlscout", "--threads", str(self.threads), "--ram", str(self.ram), "--run", cfg["run"], "run",
                            "--cases", case_file(case), "--cve", cve, "--fresh"]
                    args += ["--no-llm"] if cfg.get("no_llm") else []
                    for s in cfg.get("set") or []:
                        args += ["--set", s]
                    proc = subprocess.run(args, env=env, capture_output=True, text=True,
                                          timeout=int(cfg.get("timeout_min", 120)) * 60)
                rdir = os.path.join(config.case_dir(cve), "runs", cfg["baseline"].lower() if cfg.get("baseline") else cfg["run"])
                os.makedirs(rdir, exist_ok=True)
                open(os.path.join(rdir, "stdout.log"), "w").write((proc.stdout or "")[-20000:] + "\n--- stderr\n" + (proc.stderr or "")[-20000:])
                res = json.load(open(os.path.join(rdir, "result.json"))) if os.path.isfile(os.path.join(rdir, "result.json")) else {}
                unit["status"] = res.get("status", "error")
                # T1 after the method finished (the method never sees ground truth)
                if unit["status"] == "accepted":
                    prev = config.RUN
                    try:
                        if cfg.get("baseline"):
                            self._score_baseline(case, cfg["baseline"].lower())
                        else:
                            config.RUN = cfg["run"]
                            gt.score_run_case(case, self.threads)
                    finally:
                        config.RUN = prev
                    g = os.path.join(rdir, "gt.json")
                    unit["Success"] = json.load(open(g)).get("Success") if os.path.isfile(g) else None
                dst = os.path.join(OUT, "runs", cve, os.path.basename(rdir))
                shutil.copytree(rdir, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("_cache", "work", "*.bqrs", "packs"))
            except subprocess.TimeoutExpired:
                unit["status"] = "unit-timeout"
            except Exception as e:  # noqa: BLE001
                unit.update({"status": "error", "error": str(e)[-1000:]})
                traceback.print_exc()
            finally:
                self.drop_dbs(cve, found[cve])
            unit["sec"] = round(time.time() - t)
            _log(f"[{unit['status']}] {cfg['run']} {cve} {unit['sec']}s")
            return unit

    def run(self) -> None:
        os.makedirs(OUT, exist_ok=True)
        _log(f"job {self.spec['id']} kind={self.spec['kind']} cases={len(self.spec['cases'])}")
        if self.spec["kind"] == "db":
            self.run_db()
        else:
            self.run_runs()
        self.save_done()
        _log("finished")


def _unit_from_prepared(sdir: str, cve: str, meta: dict) -> dict | None:
    """Archive entry of a finished case from its prepared.json (database and tree paths are keyed by commit)."""
    from .. import config

    arch = {}
    for side in ("old", "new"):
        db = meta.get(f"db_{side}", "")
        rel = os.path.relpath(db, config.WORK) if db.startswith(config.WORK) else db.split("/qlwork/", 1)[-1]
        if not os.path.isfile(os.path.join(sdir, "archive", rel + ".tar.gz")):
            return None
        arch[f"db_{side}"] = rel + ".tar.gz"
        slug, sha = os.path.basename(rel).split("@", 1)
        trel = os.path.join("_trees", slug, sha)
        arch[f"tree_{side}"] = trel + ".tar.gz"
    return {"cve": cve, "status": "ok", "archive": arch}


def case_file(case) -> str:
    from .configs import CASESETS
    from .. import config
    from ..cli import load_cases

    for files in CASESETS.values():
        for f in files:
            if any(c.cve == case.cve for c in load_cases([f])):
                return f
    return os.path.join(config.CASES, "test_java.json")


def main(spec_path: str) -> int:
    Job(json.load(open(spec_path))).run()
    return 0

from __future__ import annotations

import contextlib
import csv
import fcntl
import hashlib
import io
import json
import os
import platform
import shutil
import signal
import subprocess
import threading
import time
from dataclasses import dataclass, field
from typing import Optional


class CodeQLError(RuntimeError):
    pass


class QueryTimeout(CodeQLError):
    """A single CodeQL invocation exceeded `CodeQL.timeout` seconds."""


@contextlib.contextmanager
def _db_lock(db: str):
    path = os.path.join(db, ".qlscout.lock")
    with open(path, "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


ORIGIN = ".qlscout.origin"


def db_identity(db: str) -> str:
    """The database a result belongs to: a clone shares the results (and the cache) of its origin."""
    f = os.path.join(db, ORIGIN)
    return open(f).read().strip() if os.path.isfile(f) else os.path.realpath(db)


def clone_db(db: str, name: str) -> str:
    """A private copy `<db>@<name>` of a database, so that two runs of the same case do not wait for each other's
    lock on the evaluation cache. APFS clone (`cp -c`): instant and copy-on-write; plain copy elsewhere."""
    target = f"{db.rstrip('/')}@{name}"
    if os.path.isfile(os.path.join(target, ORIGIN)):
        return target
    tmp = target + ".tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    with _db_lock(db):  # do not copy an evaluation cache that another process is writing
        flag = ["-c"] if platform.system() == "Darwin" else []
        r = subprocess.run(["cp", *flag, "-R", db, tmp], capture_output=True, text=True)
        if r.returncode != 0:
            shutil.rmtree(tmp, ignore_errors=True)
            r = subprocess.run(["cp", "-R", db, tmp], capture_output=True, text=True)
            if r.returncode != 0:
                raise CodeQLError(f"cannot clone {db}: {r.stderr.strip()[-500:]}")
    with contextlib.suppress(FileNotFoundError):
        os.remove(os.path.join(tmp, ".qlscout.lock"))
    with open(os.path.join(tmp, ORIGIN), "w") as f:
        f.write(db_identity(db))
    shutil.rmtree(target, ignore_errors=True)
    os.rename(tmp, target)
    return target


def _sha(*parts: str) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(p.encode("utf-8", "replace"))
        h.update(b"\0")
    return h.hexdigest()[:16]


@dataclass
class CodeQL:
    bin: str
    cache_dir: str
    threads: int = 0
    ram: int = 0
    timeout: int = 3600
    deadline: Optional[float] = None  # absolute time.time() after which no query may run (search wall clock)
    runs: int = 0  # number of real query evaluations (cache hits excluded)
    seconds: float = 0.0
    log: list = field(default_factory=list)
    _lock: object = field(default_factory=threading.Lock, repr=False)

    def available(self) -> bool:
        return bool(shutil.which(self.bin) or os.path.isfile(self.bin))

    def _exec(self, args: list[str], env=None, cwd=None, timeout: int | None = None) -> subprocess.CompletedProcess:
        # own process group, so that a timeout also stops the evaluator JVM and releases the DB cache lock
        limit = timeout or self.timeout or None
        if self.deadline is not None and args[:1] in (["query"], ["database"]):
            left = int(self.deadline - time.time())
            if left <= 0:
                raise QueryTimeout(f"codeql {' '.join(args[:2])}: wall-clock deadline reached")
            limit = min(limit, left) if limit else left
        proc = subprocess.Popen([self.bin, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                env=env, cwd=cwd, start_new_session=True)
        try:
            out, err = proc.communicate(timeout=limit)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            proc.communicate()
            raise QueryTimeout(f"codeql {' '.join(args[:2])}: timed out after {limit}s")
        p = subprocess.CompletedProcess(proc.args, proc.returncode, out, err)
        if p.returncode != 0:
            raise CodeQLError(f"codeql {' '.join(args[:2])}: {(p.stderr or p.stdout).strip()[-3000:]}")
        return p

    # ---------------------------------------------------------------- DB
    def bundled_jdk(self) -> Optional[str]:
        root = os.path.dirname(os.path.realpath(shutil.which(self.bin) or self.bin))
        cands = ["java-aarch64", "java"] if platform.machine() in ("arm64", "aarch64") else ["java", "java-aarch64"]
        for plat in ("osx64", "linux64", "win64"):
            for c in cands:
                d = os.path.join(root, "tools", plat, c)
                if os.path.isfile(os.path.join(d, "bin", "javac")):
                    return d
        return None

    def create_db(self, language: str, source_root: str, db: str, extra: list[str] | None = None,
                  env_extra: dict | None = None) -> str:
        if os.path.isfile(os.path.join(db, "codeql-database.yml")) and os.path.isdir(os.path.join(db, "db-" + language)):
            return db
        os.makedirs(os.path.dirname(os.path.abspath(db)), exist_ok=True)
        if os.path.isdir(db):  # left over by an interrupted build: CodeQL refuses to overwrite it
            shutil.rmtree(db, ignore_errors=True)
        env = {**os.environ, **(env_extra or {})}
        t = time.time()
        limits = ([f"--threads={self.threads}"] if self.threads else []) + ([f"--ram={self.ram}"] if self.ram else [])
        self._exec(["database", "create", db, f"--language={language}", f"--source-root={source_root}", "--overwrite",
                    *limits, *(extra or [])], env=env)
        self.log.append({"op": "create_db", "db": db, "sec": round(time.time() - t, 1)})
        return db

    # ---------------------------------------------------------------- query
    def write_pack(self, pack_dir: str, name: str, dependency: str, files: dict[str, str]) -> None:
        os.makedirs(pack_dir, exist_ok=True)
        name = "".join(ch if ch.isalnum() else "-" for ch in name.lower()).strip("-") or "pack"
        with open(os.path.join(pack_dir, "qlpack.yml"), "w") as f:
            f.write(f"name: qlscout/{name}\nversion: 0.0.1\ndependencies:\n  {dependency}: \"*\"\n")
        for rel, text in files.items():
            with open(os.path.join(pack_dir, rel), "w") as f:
                f.write(text)
        lock = os.path.join(pack_dir, "codeql-pack.lock.yml")
        if not os.path.exists(lock):
            subprocess.run([self.bin, "pack", "install", pack_dir], capture_output=True, text=True, timeout=600)

    def compile(self, query: str) -> tuple[bool, str]:
        p = subprocess.run([self.bin, "query", "compile", "--check-only", query], capture_output=True, text=True,
                           timeout=self.timeout)
        return p.returncode == 0, ((p.stderr or "") + (p.stdout or "")).strip()[-4000:]

    def _key(self, query: str, db: str) -> str:
        pack = os.path.dirname(query)
        text = "".join(open(os.path.join(pack, f)).read() for f in sorted(os.listdir(pack)) if f.endswith((".ql", ".qll")))
        return _sha(text, db_identity(db), os.path.basename(query))

    def run_rows(self, query: str, db: str, tag: str = "") -> list[list[str]]:
        return self.run_many([query], db, tag)[0]

    def run_many(self, queries: list[str], db: str, tag: str = "", timeout: int | None = None) -> list[list[list[str]]]:
        """Evaluate several queries on one database in a single CodeQL process (shared evaluator and caches).

        Returns the #select rows of each query (no header). Results are cached by hash of pack contents + DB;
        cache hits do not count as evaluations. `timeout` overrides `self.timeout` for this call only (thread safe).
        """
        os.makedirs(self.cache_dir, exist_ok=True)
        out: list = [None] * len(queries)
        todo = []
        for i, q in enumerate(queries):
            key = self._key(q, db)
            cached = os.path.join(self.cache_dir, key + ".json")
            if os.path.isfile(cached):
                out[i] = json.load(open(cached))
            else:
                todo.append((i, q, key))
        if not todo:
            return out
        args = ["database", "run-queries", db, *[q for _, q, _ in todo], "--rerun"]
        with _db_lock(db):  # CodeQL locks the evaluation cache of a database; serialize across processes
            return self._run_locked(args, todo, out, db, tag, timeout)

    def cache_path(self, query: str, db: str) -> str:
        return os.path.join(self.cache_dir, self._key(query, db) + ".json")

    def _run_locked(self, args, todo, out, db, tag, timeout=None):
        if self.threads:
            args.append(f"--threads={self.threads}")
        if self.ram:
            args.append(f"--ram={self.ram}")
        t = time.time()
        self._exec(args, timeout=timeout)
        dt = time.time() - t
        for i, q, key in todo:
            bqrs = self._result_path(q, db)
            dec = self._exec(["bqrs", "decode", "--format=csv", "--result-set=#select", bqrs]).stdout
            rows = list(csv.reader(io.StringIO(dec)))[1:]
            json.dump(rows, open(os.path.join(self.cache_dir, key + ".json"), "w"))
            out[i] = rows
        with self._lock:
            self.runs += len(todo)
            self.seconds += dt
            self.log.append({"op": "run", "tag": tag, "db": db, "sec": round(dt, 1), "queries": len(todo),
                             "rows": [len(out[i]) for i, _, _ in todo]})
        return out

    @staticmethod
    def _result_path(query: str, db: str) -> str:  # noqa: D401
        """Where `database run-queries` stores a query result: <db>/results/<pack name>/<query path>.bqrs."""
        pack = os.path.dirname(query)
        name = ""
        for line in open(os.path.join(pack, "qlpack.yml")):
            if line.startswith("name:"):
                name = line.split(":", 1)[1].strip()
        return os.path.join(db, "results", *name.split("/"), os.path.basename(query)[:-3] + ".bqrs")

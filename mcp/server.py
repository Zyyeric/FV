"""fv MCP server: run TLA+ checks (SANY, TLC) as background tasks, with one verdict per run.

Tools:
  fv_sany(spec)                                       parse and semantic-check a spec (blocking)
  fv_start(mode, spec, config, trace, minutes, depth) start check | witness | simulate | trace; returns a task id
  fv_wait(task_ids, timeout_seconds, mode)            wait for any/all tasks; returns their verdicts
  fv_check_all(checks_file, timeout_seconds)          run every check in a JSON file; compare each with its expected verdict

Exit codes in results: 0 = as hoped (PASS / ACCEPTED / all witnesses reached), 1 = finding, 2 = no verdict.
Each run writes tlc.log, result.json and cex.json (if any) under ~/fv-work/.tasks/<id>/, so waits survive restarts.
Environment: TLA2TOOLS, COMMUNITY_MODULES, JAVA (Java 11+); defaults point at ~/fv-harnesses/tools and Homebrew's openjdk@21.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

HOME = Path.home()
TOOLS = Path(os.environ.get("FV_TOOLS_DIR", HOME / "fv-harnesses" / "tools"))
TLA2TOOLS = Path(os.environ.get("TLA2TOOLS", TOOLS / "tla2tools.jar"))
COMMUNITY = Path(os.environ.get("COMMUNITY_MODULES", TOOLS / "CommunityModules-deps.jar"))
_BREW_JAVA = Path("/opt/homebrew/opt/openjdk@21/bin/java")
JAVA = os.environ.get("JAVA") or (str(_BREW_JAVA) if _BREW_JAVA.exists() else "java")
TASKS = Path(os.environ.get("FV_TASKS_DIR", HOME / "fv-work" / ".tasks"))
MODES = {"check", "witness", "simulate", "trace"}
MAX_WAIT = 3600

TOOL_ERROR = re.compile(r"Semantic errors|Fatal errors|Parsing or semantic analysis failed|Error: (TLC threw|Attempted|In evaluation|Evaluating)|Unknown operator")
VIOLATION = re.compile(r"Invariant \w+ is violated|Temporal properties were violated|Temporal property \w+ was violated|Action property \w+ is violated|Deadlock reached")


def _classpath(need_community: bool = False) -> str:
    if not TLA2TOOLS.exists():
        raise FileNotFoundError(f"tla2tools.jar not found at {TLA2TOOLS} (set TLA2TOOLS)")
    if need_community and not COMMUNITY.exists():
        raise FileNotFoundError(f"CommunityModules-deps.jar not found at {COMMUNITY} (set COMMUNITY_MODULES)")
    return f"{TLA2TOOLS}:{COMMUNITY}" if COMMUNITY.exists() else str(TLA2TOOLS)


def _abs(path: str, base: Path | None = None) -> Path:
    p = Path(path).expanduser()
    return (p if p.is_absolute() else (base or Path.cwd()) / p).resolve()


# ---------- the judge: run TLC once and decide the verdict ----------

def _run_tlc(meta: dict, out: Path) -> dict:
    spec, cfg, mode = Path(meta["spec"]), Path(meta["config"]), meta["mode"]
    trace = meta.get("trace") or ""
    log = out / "tlc.log"
    args = ["-config", str(cfg), "-noGenerateSpecTE", "-metadir", str(out / "states")]
    if mode == "trace":
        args += ["-workers", "1", "-deadlock"]  # a finished trace has no successor; that is not a deadlock
    else:
        args += ["-workers", "auto", "-coverage", "60"]
    if mode == "check":
        args += ["-dumpTrace", "json", str(out / "cex.json")]
    elif mode == "witness":
        args += ["-continue"]
    elif mode == "simulate":
        args += ["-simulate", "-depth", str(meta.get("depth", 100)), "-dumpTrace", "json", str(out / "cex.json")]
    env = dict(os.environ, FV_TRACE=trace)
    limit = int(meta.get("minutes", 30)) * 60
    # Simulation never finishes on its own: let TLC stop itself at the limit so it prints its statistics.
    jvm = [f"-Dtlc2.TLC.stopAfter={limit}"] if mode == "simulate" else []
    grace = 120 if mode == "simulate" else 0
    cmd = [JAVA, "-XX:+UseParallelGC", *jvm, "-cp", _classpath(mode == "trace"), "tlc2.TLC", *args, spec.stem]
    timed_out = False
    with open(log, "w") as f:
        proc = subprocess.Popen(cmd, cwd=spec.parent, stdout=f, stderr=subprocess.STDOUT, env=env)
        try:
            rc = proc.wait(timeout=limit + grace)
        except subprocess.TimeoutExpired:
            timed_out = True
            proc.terminate()
            try:
                rc = proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.kill()
                rc = proc.wait()
    shutil.rmtree(out / "states", ignore_errors=True)
    text = log.read_text(errors="replace")
    res = {"log": str(log), "tlc_exit": rc}
    if m := re.search(r"TLC2 Version (\S+)", text):
        res["tlc_version"] = m.group(1)
    if m := re.findall(r".*states generated.*", text):
        res["states"] = m[-1].strip()
    depth = re.findall(r"depth of the complete state graph search is (\d+)", text)
    if depth:
        res["depth"] = int(depth[-1])
    if mode != "trace":
        res["never_taken_actions"] = [f"{a} (line {l})" for a, l in
                                      re.findall(r"^<(\w+) line (\d+),.*>: 0:0$", text, re.M)]
    if (out / "cex.json").exists():
        res["counterexample"] = str(out / "cex.json")

    def done(code: int, verdict: str) -> dict:
        res.update(exit_code=code, verdict=verdict)
        return res

    if TOOL_ERROR.search(text):
        return done(2, "TOOL ERROR: see log")
    if mode == "simulate":
        # Simulation runs until it finds a violation or is stopped, so the time limit is its normal end.
        if m := re.findall(r"(\d+) traces generated", text):
            res["traces"] = int(m[-1])
        if m := VIOLATION.search(text):
            res["violated"] = m.group(0)
            res["counterexample_states"] = len(re.findall(r"^State \d+:", text, re.M))
            return done(1, f"VIOLATION: {m.group(0)}")
        if timed_out or rc == 0:
            return done(0, f"NO VIOLATION FOUND in {res.get('traces', '?')} random runs (not exhaustive)")
        return done(2, f"TOOL ERROR (exit {rc}): see log")
    if timed_out:
        return done(2, f"TIMEOUT after {meta.get('minutes', 30)}m: not exhaustive; nothing is proved beyond the states reached")
    if mode == "check":
        if m := VIOLATION.search(text):
            res["violated"] = m.group(0)
            res["counterexample_states"] = len(re.findall(r"^State \d+:", text, re.M))
            return done(1, f"VIOLATION: {m.group(0)}")
        if rc == 0:
            return done(0, "PASS: exhaustive for this config only")
        return done(2, f"TOOL ERROR (exit {rc}): see log")
    if mode == "witness":
        wanted = sorted(set(re.findall(r"\bWitness_\w+", cfg.read_text())))
        if not wanted:
            return done(2, "TOOL ERROR: no Witness_* invariants in the config")
        reached = sorted(set(re.findall(r"Invariant (Witness_\w+) is violated", text)))
        res["reached"] = reached
        res["not_reached"] = [w for w in wanted if w not in reached]
        if res["not_reached"]:
            return done(1, "WITNESS MISSING: the spec cannot reach a state it should (over-constrained or wrong config)")
        return done(0, "ALL WITNESSES REACHED")
    # trace: success = TLC consumed the whole log, i.e. TraceNotFullyMatched was violated
    if "Invariant TraceNotFullyMatched is violated" in text:
        return done(0, "TRACE ACCEPTED: the spec explains every line of the trace")
    if rc == 0:
        matched = max(res.get("depth", 1) - 1, 0)
        res["matched_lines"] = matched
        return done(1, f"TRACE REJECTED: spec matched {matched} line(s); no spec step explains trace line {matched + 1}")
    return done(2, f"TOOL ERROR (exit {rc}): see log")


def _worker(task_dir: str) -> None:
    out = Path(task_dir)
    meta = json.loads((out / "meta.json").read_text())
    try:
        res = _run_tlc(meta, out)
    except Exception as e:  # never leave a task without a result
        res = {"exit_code": 2, "verdict": f"TOOL ERROR: {e}"}
    tmp = out / "result.json.tmp"
    tmp.write_text(json.dumps(res, indent=2))
    tmp.replace(out / "result.json")


# ---------- task plumbing ----------

def _start(mode: str, spec: str, config: str, trace: str = "", minutes: int = 30, depth: int = 100,
           base: Path | None = None) -> dict:
    if mode not in MODES:
        return {"error": f"mode must be one of {sorted(MODES)}"}
    if mode == "trace" and not trace:
        return {"error": "trace mode needs trace=<path to .ndjson>"}
    meta = {"mode": mode, "spec": str(_abs(spec, base)), "config": str(_abs(config, base)),
            "trace": str(_abs(trace, base)) if trace else "", "minutes": minutes, "depth": depth}
    for key in ("spec", "config", "trace"):
        if meta[key] and not Path(meta[key]).exists():
            return {"error": f"{key} not found: {meta[key]}"}
    task_id = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    d = TASKS / task_id
    d.mkdir(parents=True)
    (d / "meta.json").write_text(json.dumps(meta))
    subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--worker", str(d)],
                     start_new_session=True, stdin=subprocess.DEVNULL,
                     stdout=open(d / "worker.log", "w"), stderr=subprocess.STDOUT)
    return {"task_id": task_id, "state": "running", "task_dir": str(d)}


def _status(task_id: str) -> dict:
    d = TASKS / task_id
    if not (d / "meta.json").exists():
        return {"task_id": task_id, "state": "unknown task"}
    meta = json.loads((d / "meta.json").read_text())
    if not (d / "result.json").exists():
        return {"task_id": task_id, "state": "running", **meta}
    return {"task_id": task_id, "state": "done", **meta, **json.loads((d / "result.json").read_text())}


def _wait(task_ids: list[str], timeout_seconds: int, mode: str = "any") -> list[dict]:
    deadline = time.time() + min(max(timeout_seconds, 0), MAX_WAIT)
    while True:
        statuses = [_status(t) for t in task_ids]
        done = [s["state"] != "running" for s in statuses]
        if (any(done) if mode == "any" else all(done)) or time.time() >= deadline:
            return statuses
        time.sleep(2)


EXPECT = {  # expected verdict -> (mode, exit code)
    "pass": ("check", 0), "violation": ("check", 1), "no_violation": ("simulate", 0),
    "reached": ("witness", 0), "accepted": ("trace", 0), "rejected": ("trace", 1),
}


# ---------- MCP tools ----------

def fv_sany(spec: str) -> dict:
    """Parse and semantic-check a TLA+ spec. Returns ok, and SANY's output when there are errors."""
    p = _abs(spec)
    if not p.exists():
        return {"ok": False, "output": f"spec not found: {p}"}
    r = subprocess.run([JAVA, "-cp", _classpath(), "tla2sany.SANY", p.name], cwd=p.parent,
                       capture_output=True, text=True, timeout=300)
    text = r.stdout + r.stderr
    ok = not re.search(r"\*\*\* Errors|Fatal errors|Could not parse|Parse Error|Semantic errors", text)
    return {"ok": ok, "output": "" if ok else text.strip()[-4000:]}


def fv_start(mode: str, spec: str, config: str, trace: str = "", minutes: int = 30, depth: int = 100) -> dict:
    """Start a TLC run in the background and return its task id.

    mode: check (exhaustive BFS; deadlock is checked unless the config says CHECK_DEADLOCK FALSE),
    witness (every Witness_* invariant in the config must be violated, i.e. reached),
    simulate (random runs up to `depth` steps; not exhaustive), or
    trace (Trace.tla must explain every line of `trace`, an .ndjson file exposed to TLA+ as IOEnv.FV_TRACE).
    The run stops after `minutes`; a stopped run has no verdict.
    """
    return _start(mode, spec, config, trace, minutes, depth)


def fv_wait(task_ids: list[str], timeout_seconds: int = MAX_WAIT, mode: str = "any") -> list[dict]:
    """Wait up to timeout_seconds (max 3600) for any (or all) of the tasks to finish, and return each task's status.

    A finished task has `verdict`, `exit_code` (0 = as hoped, 1 = finding, 2 = no verdict), `states`, `depth`,
    `never_taken_actions`, `violated` and `counterexample` (path to cex.json) for violations,
    `reached` / `not_reached` for witness runs, and `matched_lines` for rejected traces.
    Call again with the same ids to keep waiting.
    """
    return _wait(task_ids, timeout_seconds, mode)


def fv_check_all(checks_file: str, timeout_seconds: int = MAX_WAIT) -> dict:
    """Run every check listed in a JSON file and compare each verdict with the expected one.

    The file holds a list of {"name", "spec", "config", "expect", optional "trace", "minutes", "depth", "violates"},
    with paths relative to the file. expect is one of: pass, violation, no_violation, reached, accepted, rejected.
    "violates" (for expect=violation) names the invariant or property that must be the one violated.
    Returns all_as_expected, and each check's result with as_expected. If some checks are still running when
    the wait ends, their task ids are returned so you can call fv_wait.
    """
    path = _abs(checks_file)
    checks = json.loads(path.read_text())
    started, results = [], []
    for c in checks:
        exp = c.get("expect")
        if exp not in EXPECT:
            results.append({"name": c.get("name"), "error": f"expect must be one of {sorted(EXPECT)}"})
            continue
        mode = EXPECT[exp][0]
        t = _start(mode, c["spec"], c["config"], c.get("trace", ""), c.get("minutes", 30), c.get("depth", 100), path.parent)
        if "error" in t:
            results.append({"name": c.get("name"), "error": t["error"]})
        else:
            started.append((c, t["task_id"]))
    statuses = _wait([t for _, t in started], timeout_seconds, "all") if started else []
    for (c, _), s in zip(started, statuses):
        r = {"name": c.get("name"), "expect": c["expect"], **{k: s.get(k) for k in
             ("task_id", "state", "verdict", "exit_code", "violated", "never_taken_actions", "not_reached", "log")}}
        if s["state"] == "done":
            ok = s.get("exit_code") == EXPECT[c["expect"]][1]
            if ok and c.get("violates"):
                ok = c["violates"] in (s.get("violated") or "")
            r["as_expected"] = ok
        results.append(r)
    return {"all_as_expected": all(r.get("as_expected") for r in results),
            "still_running": [r["task_id"] for r in results if r.get("state") == "running"],
            "results": results}


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        _worker(sys.argv[2])
    else:
        from mcp.server.fastmcp import FastMCP
        mcp = FastMCP("fv")
        for tool in (fv_sany, fv_start, fv_wait, fv_check_all):
            mcp.tool()(tool)
        mcp.run()

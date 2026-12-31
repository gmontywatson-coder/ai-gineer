"""Run a long build or check on its own and report once, in a page.

    python3 -m aigineer.job export -- python3 build.py export

Start it as a background command and carry on or end the turn: the one completion notice carries everything needed to
decide what's next. Don't sleep, poll or re-read the log while it runs. Each look costs a model call, and a wait longer
than the prompt cache's life makes the whole conversation be written to that cache again.

The summary (at most about 40 lines) gives pass, fail or incomplete, the time, each kind of problem with the first few
in full, what changed, and where the complete log and results are. Nothing is thrown away: the full log, check.json and
report.md stay on disk to be opened when a line needs a closer look.

A job that died, timed out or left no fresh check.json is INCOMPLETE, never clean. Exit code: 0 clean, 1 problems found,
2 incomplete."""
import argparse, collections, json, math, os, signal, subprocess, sys, time, uuid

SHOW = 6             # problems of one kind printed in full
WIDTH = 230


def _short(x):
    x = " ".join(str(x).split())
    return x if len(x) <= WIDTH else x[:WIDTH - 3] + "..."


def _fresh(root, since):
    """check.json files written by this job"""
    out = []
    for d, sub, fs in os.walk(root):
        sub[:] = [s for s in sub if not s.startswith(".") and s not in ("__pycache__", "parts", "vendor")]
        if "check.json" in fs and os.path.getmtime(os.path.join(d, "check.json")) >= since - 1:
            out.append(os.path.join(d, "check.json"))
    return sorted(out)


def _owner(path):
    """the id of the job that wrote this check.json: "" when no job did, or an older copy of the library"""
    try:
        with open(path) as f:
            c = json.load(f)
        return c.get("job_id", "") if isinstance(c, dict) and c else "unreadable"
    except (OSError, ValueError):
        return "unreadable"


def summarize(path, job_id=None):
    """(problem count, lines) from one check.json"""
    with open(path) as stream:
        c = json.load(stream)
    if job_id and c.get("job_id") != job_id:
        raise ValueError("result not from this job")
    mass = c["mass"]["mass_lb"]
    if not (type(mass) in (int, float) and math.isfinite(mass) and mass >= 0
            and isinstance(c["mass"]["parts"], list) and c["mass"]["parts"]
            and isinstance(c["problems"], list) and isinstance(c["quality"], dict)
            and isinstance(c["review"], dict)
            and all(isinstance(x, list) for k in ("quality","review") for x in c[k].values())):
        raise ValueError("incomplete check.json")
    L, n = [], 0
    m = c.get("mass", {})
    L.append(f"{os.path.basename(os.path.dirname(path))}: {len(m.get('parts', []))} parts, {m.get('mass_lb')} lb")
    pr = c.get("problems", [])
    n += len(pr)
    if pr:
        L.append(f"  clearance: {len(pr)}")
        for x in pr[:SHOW]:
            v = f"overlap {x.get('vol_in3')} in^3" if x["kind"] == "overlap" else \
                f"{x.get('nominal')} nominal, {x.get('worst')} worst, needs {x.get('need')}"
            L.append("    " + _short(f"{x['a'].split()[0]} / {x['b'].split()[0]}: {v}" + (f". {x['why'].capitalize()}" if x.get("why") else "")))
        if len(pr) > SHOW:
            L.append(f"    and {len(pr) - SHOW} more in check.json")
    for k, v in c.get("quality", {}).items():
        n += len(v)
        L += ["    " + _short(f"{k}: {x}") for x in v[:3]] + ([f"    {k}: {len(v) - 3} more"] if len(v) > 3 else [])
    rv = c.get("review", {})
    if rv:
        L.append(f"  for review, not failures: {sum(len(v) for v in rv.values())} on {len(rv)} parts or topics (report.md)")
    if not n:
        L.append("  no clearance, quality, service or budget problem")
    return n, L


def run(cmd, name="job", out=".aigineer_cache/jobs", timeout=None, watch=".", expect=()):
    os.makedirs(out, exist_ok=True)
    strict = name.lower().startswith("export") or bool(expect)
    job_id = uuid.uuid4().hex
    child_env = dict(os.environ, AIGINEER_RESULT_ID=job_id)
    stamp = time.strftime("%Y%m%d-%H%M%S") + "-" + job_id[:12]
    log, rec = os.path.join(out, f"{name}-{stamp}.log"), os.path.join(out, f"{name}.json")
    t0 = time.time()
    state = dict(name=name, command=cmd, started=t0, pid=None, state="running", log=os.path.abspath(log))
    with open(log, "wb") as f:
        p = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, start_new_session=True, env=child_env)
        state["pid"] = p.pid
        _put(rec, state)
        why = ""
        try:
            code = p.wait(timeout)
        except subprocess.TimeoutExpired:
            why = f"stopped after its {timeout:.0f} s limit"
            os.killpg(p.pid, signal.SIGKILL); code = p.wait()
        except KeyboardInterrupt:
            why = "interrupted"
            os.killpg(p.pid, signal.SIGKILL); code = p.wait()
    n, L, seen, other = 0, [], [], []
    for c in _fresh(watch, t0):                        # another build may be writing in the same folder: its results are not this job's
        (seen if _owner(c) in (job_id, "unreadable") else other).append(os.path.realpath(c))
    if strict:
        seen = sorted({os.path.realpath(x) for x in expect} | set(seen))      # what was asked for has to be there, and be this job's
        if not seen:
            why = why or "this job published no check.json"
    for c in seen:
        try:
            k, ls = summarize(c, job_id)
            if strict:
                from . import release
                bad = release.verify(os.path.dirname(c))
                if bad:
                    raise ValueError(bad[0])
                with open(os.path.join(os.path.dirname(c), "manifest.json")) as fh:
                    mf = json.load(fh)
                if "check.json" not in mf["files"] or not mf.get("parts"):
                    raise ValueError("unchecked result or missing parts")
            n += k; L += ls + [f"  full results: {c}"]
        except Exception as e:
            why = why or f"{c}: {type(e).__name__} {_short(e)}"
    if code:
        why = why or f"exit code {code}"
    done = not why
    verdict = "INCOMPLETE: " + why if not done else "PROBLEMS FOUND" if n else "CLEAN" if seen else "FINISHED (no check.json written)"
    head = f"{name}: {verdict}, {time.time() - t0:.0f} s"
    if not done:                                       # the last lines usually say why
        with open(log, errors="replace") as f:
            tail = list(collections.deque((_short(x) for x in f if x.strip() and "Warning" not in x), 12))
        L = ["  nothing may be called clean from this run; last output:"] + ["    " + x for x in tail] + (["  written before it stopped:"] + L if L else [])
    if len(L) > 36:
        L = L[:35] + [f"  {len(L)-35} further lines omitted. All result paths in {rec}"]
    if other:
        L.append(f"  not counted: {len(other)} fresh check.json that this job didn't write, such as {other[0]}")
    text = "\n".join([head] + L + [f"  full log: {os.path.abspath(log)} ({os.path.getsize(log) / 1024:.0f} KB)"])
    state.update(state="done" if done else "incomplete", verdict=verdict, problems=n, exit=code, seconds=round(time.time() - t0, 1),
                 results=seen, summary=text)
    _put(rec, state)
    return (2 if not done else 1 if n else 0), text


def _put(path, d):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, path)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" not in argv:
        sys.exit("usage: python3 -m aigineer.job NAME [--timeout SECONDS] [--watch DIR] -- COMMAND ...")
    i = argv.index("--")
    a = argparse.ArgumentParser(prog="aigineer.job")
    a.add_argument("name"); a.add_argument("--timeout", type=float); a.add_argument("--watch", default=".")
    a.add_argument("--expect", action="append", default=[], help="required published check.json path (repeat for each module)")
    o = a.parse_args(argv[:i])
    code, text = run(argv[i + 1:], o.name, timeout=o.timeout, watch=o.watch, expect=o.expect)
    print(text)
    sys.exit(code)


if __name__ == "__main__":
    main()

"""python3 run.py --lib <plugin>/skills/ai-gineer/lib --out result.json [--jobs N] [--only name,...] [--timeout seconds]
Runs every case with that copy of the plugin, each in its own process. Exit 1 if a case crashed, ran out of time, gave no result, or
a step isn't what cases.py says it must be. Then: python3 compare.py old.json new.json"""
import argparse, concurrent.futures as cf, json, os, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))


def one(name, lib):
    sys.path[:0] = [lib, HERE]
    w = tempfile.mkdtemp(prefix="qual_"); os.environ["AIGINEER_CACHE"] = os.path.join(w, "cache"); os.chdir(w)
    f = os.environ.get("QUAL_TEST_FAULT", "").split(":")           # the suite's own test: a case that dies or hangs
    if f[-1] == name:
        os._exit(7) if f[0] == "exit" else time.sleep(1e6)
    import warnings; warnings.filterwarnings("ignore")
    import aigineer as A
    assert os.path.abspath(A.__file__).startswith(os.path.abspath(lib)), A.__file__
    import cases
    if os.environ.get("QUAL_PAIR"):
        cases.PAIR = tuple(json.loads(os.environ["QUAL_PAIR"]))
    if name == "PAIR":
        return cases._colliding(A)
    t = time.time(); r = cases.CASES[name](A, w)
    return dict(steps=r, seconds=round(time.time() - t, 1))


def spawn(name, lib, env=None, timeout=900):
    try:
        o = subprocess.run([sys.executable, os.path.abspath(__file__), "--one", name, "--lib", lib], capture_output=True, text=True, env=env,
                           timeout=timeout)
    except subprocess.TimeoutExpired:
        return dict(steps={}, exit=None, timeout=True, error=f"no result in {timeout:.0f} s")
    i = o.stdout.rfind("\nRESULT ")
    try:
        r = json.loads(o.stdout[i + 8:]) if i >= 0 else dict(steps={})
    except ValueError:
        r = dict(steps={})
    r["exit"] = o.returncode or (0 if i >= 0 else -1)
    if r["exit"]:
        r["error"] = (o.stderr or o.stdout)[-1500:]
    return r


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--lib", required=True); a.add_argument("--out"); a.add_argument("--one")
    a.add_argument("--jobs", type=int, default=2); a.add_argument("--only"); a.add_argument("--pair"); a.add_argument("--timeout", type=float, default=900)
    o = a.parse_args(); o.lib = os.path.abspath(o.lib)
    if o.one:
        r = one(o.one, o.lib)
        print("\nRESULT " + json.dumps(r, default=str)); sys.exit()
    sys.path.insert(0, HERE); import cases
    env = dict(os.environ, AIGINEER_WORKERS=os.environ.get("AIGINEER_WORKERS", "1"))
    if o.pair:
        env["QUAL_PAIR"] = o.pair
    names = o.only.split(",") if o.only else list(cases.CASES)
    with cf.ThreadPoolExecutor(o.jobs) as ex:
        R = dict(zip(names, ex.map(lambda n: spawn(n, o.lib, env, o.timeout), names)))
    bad = 0
    for n in names:
        if R[n]["exit"] != 0:
            bad += 1; print(f"FAILED  {n}: exit {R[n]['exit']}", R[n].get("error", "")[-700:], flush=True)
        for st in cases.EXPECT[n]:
            why = cases.wrong(n, st, R[n]["steps"].get(st)); bad += bool(why)
            R[n].setdefault("ok", {})[st] = not why
            print(("MISS  " if why else "ok    ") + f"{n}.{st}", why, flush=True)
    print(bad, "steps not as expected")
    if o.out:
        json.dump(R, open(o.out, "w"), indent=1, default=str)
    sys.exit(1 if bad else 0)

"""PERFORMANCE.md: where a build's time went, written by every export and by check_changed on request.
Read from the engine's own clocks. It never affects a result."""
import json, os, time

CLOCK = {}                     # step name -> [times, seconds]


class timed:
    """with timed("write STEP"): ..."""

    def __init__(self, name):
        self.name = name

    def __enter__(self):
        self.t = time.perf_counter()

    def __exit__(self, *a):
        c = CLOCK.setdefault(self.name, [0, 0.0])
        c[0] += 1; c[1] += time.perf_counter() - self.t


def machine():
    from .checkrun import cores, free_memory_gb, worker_count
    mem = free_memory_gb()
    d = dict(cores=cores(), free_memory_gb=None if mem is None else round(mem, 1), workers=worker_count())
    try:
        import resource
        k = 1024 * 1024
        d["peak_memory_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / k, 2)
        d["largest_worker_gb"] = round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / k, 2)
    except ImportError:
        pass
    return d


def collect(mod):
    from . import buildcache as bc, fingerprint as fp, nearby
    tm = getattr(mod, "_timing", []) or []
    kinds, ops = {}, {}
    for x in tm:
        k = kinds.setdefault(x["kind"], [0, 0.0]); k[0] += 1; k[1] += x["seconds"]
        for o, s in x["parts"].items():
            ops[o] = ops.get(o, 0) + s
    slow = sorted(tm, key=lambda x: -x["seconds"])[:15]
    runs = getattr(mod, "_runs", []) or []
    return dict(module=mod.name, machine=machine(), kernel=fp.kernel_id(),
                steps={k: dict(times=v[0], seconds=round(v[1], 2)) for k, v in CLOCK.items()},
                checks={k: dict(units=v[0], cpu_seconds=round(v[1], 1)) for k, v in kinds.items()},
                operations={k: round(v, 1) for k, v in sorted(ops.items(), key=lambda t: -t[1])},
                check_runs=[{k: round(v, 1) for k, v in r.items()} for r in runs],
                slowest=[dict(what=x["what"], seconds=round(x["seconds"], 1)) for x in slow],
                counts=dict(getattr(mod, "_stats", {}) or {}),
                part_cache=dict(bc.STATS, misses=[list(m) for m in bc.MISSES], never_cached=dict(bc.UNCACHEABLE)),
                fingerprints=dict(fp.STATS), meshes=dict(nearby.STATS))


def write(mod, root):
    d = collect(mod)
    with open(os.path.join(root, "performance.json"), "w") as f:
        json.dump(d, f, indent=1)
    m, L = d["machine"], [f"# {mod.name}: where the time went", ""]
    L += [f"- Machine: {m['cores']} cores, {m['free_memory_gb']} GB free, {m['workers']} check workers; largest process "
          f"{max(m.get('peak_memory_gb') or 0, m.get('largest_worker_gb') or 0)} GB", ""]
    for r in d["check_runs"]:
        if r["wall"] > 0:
            L.append(f"- Checks: {r['units']:.0f} units, {r['busy']:.0f} s of work done in {r['wall']:.0f} s by {r['workers']:.0f} "
                     f"process(es) ({r['busy'] / max(r['wall'], 0.1):.1f} cores busy on average)")
    c = d["counts"]
    if c:
        L.append("- " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in c.items() if v))
    L += ["", "## Steps outside the checks (s)", ""] + [f"- {k}: {v['seconds']} ({v['times']}x)" for k, v in
                                                        sorted(d["steps"].items(), key=lambda t: -t[1]["seconds"])]
    L += ["", "## Checks by kind (CPU s)", ""] + [f"- {k}: {v['cpu_seconds']} over {v['units']} units" for k, v in d["checks"].items()]
    L += ["", "## Checks by operation (CPU s)", ""] + [f"- {k}: {v}" for k, v in d["operations"].items()]
    L += ["", "## Slowest single checks", ""] + [f"- {x['what']}: {x['seconds']} s" for x in d["slowest"]]
    p = d["part_cache"]
    L += ["", "## Part cache", "", f"- {p['hits']} loaded in {p['seconds_loaded']:.1f} s, {p['built']} built in {p['seconds_built']:.1f} s"]
    L += [f"- rebuilt {fn}: {why} ({s} s)" for fn, why, s in sorted(p["misses"], key=lambda t: -t[2])[:25]]
    L += [f"- never cached: {k} reads {v}" for k, v in p["never_cached"].items()]
    with open(os.path.join(root, "PERFORMANCE.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    return d

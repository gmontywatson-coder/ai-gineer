"""A release folder that is whole or isn't there.

An export builds everything in a hidden folder beside the release (.<module>.staging-<process>), so the last good release is
not touched while parts are drawn, written and checked. When every check has an answer, every STEP file has been read
back and compared with the part it stands for, and the list of files with their SHA-256 is in manifest.json, the new folder takes
the old one's place. If anything stops before that, the old release is exactly as it was.

verify(folder) checks a release later, on any machine: every listed file is there with the bytes it was released with, and nothing
unlisted sits in parts/ or flat/."""
import hashlib, json, os, shutil

OWNED = ("parts", "flat")                 # folders that hold release files only: anything unlisted there is a leftover
UNLISTED = ("manifest.json", "performance.json", "PERFORMANCE.md")      # the list itself, and files that record times
VERTEX = 1e-6                             # in: how far a corner may move in a STEP file
SIZE = 1e-3                               # relative: volume and area (STEP drops the trim curves on spline faces, so they shift a little)


class ReleaseError(RuntimeError):
    """The new release was not published. The one before it is untouched."""


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _names(name):
    """files an export writes at the top of a release, by this version of the library or an earlier one"""
    return {f"{name}_full.step", f"{name}_simple.step", f"{name}_iso.png", f"{name}_top.png", "BOM.csv", "check.json", "report.md",
            "DRAWINGS.md", "DEPENDS.md", "CHANGE.md", "change.png", "FEATURES.md", "check.previous.json", "report.previous.md", *UNLISTED}


def _beside(root, what):
    d, n = os.path.split(os.path.abspath(root))
    return os.path.join(d, f".{n}.{what}")


def recover(root):
    """Finish or undo what a stopped export left: put the last good release back if the swap was cut short, clear dead staging."""
    d, n = os.path.split(os.path.abspath(root)); prior = _beside(root, "prior")
    if os.path.isdir(prior):
        if not os.path.isdir(root):
            os.rename(prior, root)                     # stopped between the two renames
        else:
            _keep_others(prior, root); shutil.rmtree(prior)          # stopped after them
    for x in os.listdir(d) if os.path.isdir(d) else []:
        if x.startswith(f".{n}.staging-"):
            pid = x.rsplit("-", 1)[-1]
            if pid.isdigit() and int(pid) != os.getpid() and os.path.exists(f"/proc/{pid}"):
                continue                               # another export of this module may still be running
            shutil.rmtree(os.path.join(d, x), ignore_errors=True)


def stage(root):
    recover(root)
    s = _beside(root, f"staging-{os.getpid()}")
    os.makedirs(os.path.join(s, "parts"))
    return s


def unchanged(root, manifest, rel):
    """the released file's path if it still has the bytes it was released with, else None"""
    want = (manifest.get("files") or {}).get(rel, {}).get("sha256"); p = os.path.join(root, rel)
    return p if want and os.path.isfile(p) and sha(p) == want else None


def outside_edits(root):
    """STEP files of the last release whose bytes are no longer the released ones: somebody worked on them outside this build. Each is copied to
    <module>.outside/ before anything is written, never over an earlier copy. -> what was found, in words"""
    try:
        files = json.load(open(os.path.join(root, "manifest.json"))).get("files", {})
    except (OSError, ValueError):
        return []
    out = []
    for rel, r in files.items():
        p = os.path.join(root, rel)
        if rel.lower().endswith((".step", ".stp")) and os.path.isfile(p) and sha(p) != r["sha256"]:
            to = os.path.join(root + ".outside", f"{sha(p)[:8]}_{os.path.basename(rel)}")
            os.makedirs(os.path.dirname(to), exist_ok=True)
            if not os.path.exists(to):
                shutil.copy2(p, to)
            out.append(f"{rel} was changed outside this build since the last release. That version is kept as {os.path.relpath(to, os.path.dirname(root))}; "
                       "it is not in the new release until somebody puts its change into the source")
    return out


def listing(folder):
    out = {}
    for d, _, fs in os.walk(folder):
        for f in fs:
            p = os.path.join(d, f); rel = os.path.relpath(p, folder).replace(os.sep, "/")
            if rel not in UNLISTED:
                out[rel] = dict(sha256=sha(p), bytes=os.path.getsize(p))
    return dict(sorted(out.items()))


def verify(root):
    """[] if the release folder holds exactly what its manifest says, else what is wrong."""
    try:
        m = json.load(open(os.path.join(root, "manifest.json")))
    except (OSError, ValueError) as e:
        return [f"manifest.json can't be read: {e}"]
    if m.get("unfinished"):
        return ["the export that wrote this folder did not finish"]
    if "files" not in m:
        return ["this release was made before file hashes were recorded: export it again"]
    bad = []
    for rel, r in m["files"].items():
        p = os.path.join(root, rel)
        if not os.path.isfile(p):
            bad.append(f"{rel} is missing")
        elif os.path.getsize(p) != r["bytes"] or sha(p) != r["sha256"]:
            bad.append(f"{rel} is not the file that was released")
    for k, r in m.get("parts", {}).items():
        if r["file"] not in m["files"]:
            bad.append(f"{k}: its file {r['file']} is not in the list")
    for o in OWNED:
        for d, _, fs in os.walk(os.path.join(root, o)):
            bad += [f"{rel} is not part of this release" for f in fs
                    for rel in [os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/")] if rel not in m["files"]]
    return bad


def _keep_others(old, new, name=None):
    """Files a project put in the release folder itself go along, a link as the link it is; release files that this release no longer has do not."""
    name = name or os.path.basename(os.path.abspath(new))
    try:
        listed = set(json.load(open(os.path.join(old, "manifest.json"))).get("files", {}))
    except (OSError, ValueError):
        listed = set()
    for d, ds, fs in os.walk(old):
        for f in fs + [x for x in ds if os.path.islink(os.path.join(d, x))]:
            p = os.path.join(d, f); rel = os.path.relpath(p, old).replace(os.sep, "/"); to = os.path.join(new, rel)
            if rel in listed or rel in _names(name) or rel.split("/")[0] in OWNED or rel.endswith("_stripes.png") or os.path.lexists(to):
                continue
            os.makedirs(os.path.dirname(to), exist_ok=True); shutil.copy2(p, to, follow_symlinks=False)


def publish(staged, root):
    """Swap the verified new folder in. The old one is set aside first and removed only once the new one is in place."""
    bad = verify(staged)
    if bad:
        raise ReleaseError("not published: " + "; ".join(bad[:8]))
    prior = _beside(root, "prior")
    if os.path.isdir(root):
        _keep_others(root, staged, os.path.basename(os.path.abspath(root)))      # before anything moves: a file that can't be carried over stops the release here, with the old one in place
        os.rename(root, prior)
    try:
        os.rename(staged, root)
    except OSError:
        if os.path.isdir(prior):
            os.rename(prior, root)
        raise
    if os.path.isdir(prior):
        _keep_others(prior, root)
        shutil.rmtree(prior)


# ---------------- is this file that part? ----------------
def _corners(shape, k=1.0):
    import numpy as np
    from .kernel import cls
    T = cls("BRep", "BRep_Tool"); v = [x.wrapped for x in shape.vertices()]
    P = [T.Pnt_s(x) for x in v]
    return np.array([(p.X() * k, p.Y() * k, p.Z() * k) for p in P]).reshape(-1, 3), max([T.Tolerance_s(x) for x in v], default=0.0)


def read_back(path, shapes, scale=1 / 25.4):
    """Read a STEP file the way any CAD program will, and compare it with the solids it stands for. "" or what is wrong:
    number of bodies, validity, faces, every corner within 0.000001 in, volume and area within 0.1%."""
    import numpy as np
    from scipy.spatial import cKDTree
    from build123d import import_step
    try:
        s = import_step(path)
        got = s.solids()
    except Exception as e:
        return f"can't be read back ({type(e).__name__}: {str(e)[:120]})"
    want = [x for p in shapes for x in p.solids()]
    if len(got) != len(want):
        return f"holds {len(got)} bodies, not {len(want)}"
    if not all(x.is_valid for x in got):
        return "holds an invalid body"
    n, m = sum(len(x.faces()) for x in got), sum(len(x.faces()) for x in want)
    if n != m:
        return f"has {n} faces, not {m}"
    A, B = [_corners(x) for x in want], [_corners(x, scale) for x in got]
    ta = max(t for _, t in A); a, b = np.concatenate([p for p, _ in A]), np.concatenate([p for p, _ in B])
    if len(a) and not len(b):
        return "has no corners"
    if len(a):
        far = cKDTree(b).query(a)[0].max()
        if far > VERTEX:
            return f"has a corner {far:.6f} in from where the part has it"
        far = cKDTree(a).query(b)[0].max()             # the reader may split a loose corner in two, within its tolerance
        if far > max(VERTEX, 2 * ta):
            return f"has a corner {far:.6f} in away from any of the part's"
    for what, p in (("volume", 3), ("area", 2)):
        w, g = sum(getattr(x, what) for x in want), sum(getattr(x, what) for x in got) * scale ** p
        if abs(w - g) > SIZE * abs(w):
            return f"has {what} {g:.6f}, not {w:.6f}"
    # Vertices and totals do not locate a curved edge. Match one-to-one even if
    # the reader reverses body order. This is a screen, not shape equality.
    from scipy.optimize import linear_sum_assignment
    def signature(body, scale):
        from build123d import CenterOf
        box = body.bounding_box(optimal=True)
        pts = (box.min, box.max, body.center(CenterOf.MASS))
        return [scale * v for q in pts for v in (q.X, q.Y, q.Z)]
    x = np.array([signature(z, 1.) for z in want])
    y = np.array([signature(z, scale) for z in got])
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        return "non-finite body comparison"
    tol = np.maximum(VERTEX, SIZE * np.linalg.norm(x[:,3:6] - x[:,:3], axis=1))
    good = (np.abs(x[:,None,:] - y[None,:,:]).max(axis=2) <= tol[:,None])
    src, dst = linear_sum_assignment((~good).astype(int))
    if not good[src,dst].all():
        return "body extents or mass center differ after STEP round trip"
    return ""

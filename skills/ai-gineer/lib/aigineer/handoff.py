"""One section packed so another engineer can change it, build it and undo it without the conversation that made it.

    python3 -m aigineer.handoff pack sec_x.py --to handoff/x [--zip] [--with-vendor] [--keep-review]
    python3 -m aigineer.handoff verify handoff/x          which files are no longer the ones that were packed

What goes in is a list, not a folder copied: the section and the project modules it imports, the SPEC (where the folder holds other sections, only what
this one uses, and the loads, interfaces and locks), the accepted STEP files the source names, the released STEP files, a feature map, one example patch, a guide and a manifest with every file's SHA-256. What stays out is
said in the manifest: the other sections' SPEC entries, the review tables (who questioned what), caches, and vendor geometry, which is often not ours to
pass on: the maker's files, and any released STEP that has a maker's body in it. Comments go in as written, so <folder>.review.md, beside the package and not
in it, lists every file, comment, note and name for somebody to read before it is sent. It is then built once from its own folder with an empty cache, and the manifest
says whether that gave the same shapes."""
import argparse, ast, json, os, platform, shutil, subprocess, sys, tempfile, zipfile

from .release import sha

REVIEW = ("CHALLENGES", "DELETED", "OPEN")
AGREED = ("FUNCTIONS", "INHERIT", "LOADS", "LOAD_CASES", "SERVICE", "INTERFACES", "KEEP_OPEN", "LOCKS", "GAPS", "FITS", "QUANTITY", "PROFILE", "EDIT", "CHANGE", "SPEC_REV")
STEPS = (".step", ".stp")


def sources(section):
    """the section and every module beside it that it imports, by reading them"""
    here = os.path.dirname(os.path.abspath(section)); todo, got = [os.path.basename(section)], []
    while todo:
        f = todo.pop()
        if f in got:
            continue
        got.append(f)
        for n in ast.walk(ast.parse(open(os.path.join(here, f), encoding="utf-8").read())):
            names = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""] if isinstance(n, ast.ImportFrom) else []
            for x in names:
                p = x.split(".")[0] + ".py"
                if os.path.isfile(os.path.join(here, p)):
                    todo.append(p)
    return got


def _words(text):
    """every name, attribute and string in a source: more than it uses is harmless, less would break it"""
    t = ast.parse(text)
    return {n.id for n in ast.walk(t) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(t) if isinstance(n, ast.Attribute)} | {
        n.value for n in ast.walk(t) if isinstance(n, ast.Constant) and isinstance(n.value, str)}


def slice_spec(text, users, leave=REVIEW, keep=(), whole=False):
    """The SPEC with only what `users` (sources) need. -> (text, [left out]). A review table that is asked for by name stays as an empty one."""
    tree, lines = ast.parse(text), text.splitlines(keepends=True); own = {}
    for st in tree.body:
        for t in getattr(st, "targets", [getattr(st, "target", None)] if hasattr(st, "target") else []):
            for n in (t.elts if isinstance(t, ast.Tuple) else [t]):
                own[getattr(n, "id", None)] = st
    want, todo = set(), [n for u in users for n in _words(u)] + [*AGREED, *keep]
    edit = own.get("EDIT")
    todo += list(own) if whole else []
    while todo:
        n = todo.pop()
        if n in own and n not in want and n not in leave:
            want.add(n); todo += list(_words(ast.unparse(own[n])))
    if edit is not None:
        want |= {k.value.split(".")[0] for k in ast.walk(edit) if isinstance(k, ast.Constant) and isinstance(k.value, str) and k.value.split(".")[0] in own} - set(leave)
    out, left, used = [], [], {n for u in users for n in _words(u)}; last = 0
    for st in tree.body:
        names = [n for n, s in own.items() if s is st]; a, b = st.lineno - 1, st.end_lineno
        gone = bool(names) and not want & set(names)
        above = lines[last:a]
        if gone:                                                      # its own comment goes with it: the lines that touch it from above
            while above and above[-1].lstrip().startswith("#"):
                above.pop()
        out += above
        if gone:
            left += names; out += [f"{n} = {'[]' if isinstance(st.value, ast.List) else '{}'}\n" for n in names if n in leave and n in used]
        else:
            out += lines[a:b]
        last = b
    return "".join(out + lines[last:]), left


def _named_steps(texts, here):
    s = {w for t in texts for w in _words(t) if w.lower().endswith(STEPS)}
    return sorted(w for w in s if not os.path.isabs(w) and ".." not in w.split("/") and os.path.isfile(os.path.join(here, w)))


def _build(section, cache, released):
    lib = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = dict(os.environ, AIGINEER_STAGE="preview", AIGINEER_CACHE=cache, AIGINEER_RELEASED=released, AIGINEER_LIB=lib, PYTHONDONTWRITEBYTECODE="1"); env.pop("AIGINEER_RESULT_ID", None)
    o = subprocess.run([sys.executable, section], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    got = [d for d, _, fs in os.walk(os.path.join(os.path.dirname(section), "out")) if "edit.json" in fs]
    return (json.load(open(os.path.join(got[0], "edit.json"))), got[0], o.stdout) if got and not o.returncode else (None, None, o.stdout)


def _versions():
    from importlib.metadata import PackageNotFoundError, version
    from .parts import _lib_version
    v = dict(python=platform.python_version(), aigineer_source=_lib_version())
    for p in ("build123d", "cadquery-ocp", "cadquery-ocp-novtk", "matplotlib"):
        try:
            v[p] = version(p)
        except PackageNotFoundError:
            pass
    d = os.path.dirname(os.path.abspath(__file__))
    for up in range(6):
        d = os.path.dirname(d)
        try:
            v["ai-gineer"] = json.load(open(os.path.join(d, ".claude-plugin", "plugin.json")))["version"]; break
        except (OSError, ValueError, KeyError):
            pass
    return v


def example(spec):
    """One value from EDIT, moved a tenth of its range, as a patch"""
    from .edit import _value
    for p, e in (getattr(spec, "EDIT", None) or {}).items():
        lo, hi = e.get("least"), e.get("most"); was = _value(spec, p)
        if lo is None or hi is None:
            continue
        step = (hi - lo) / 10; to = was + step if was + step <= hi else was - step
        return dict(set=[dict(at=p, was=was, to=max(1, round(to)) if isinstance(was, int) else round(to, 4), unit=e.get("unit", "in"))], by="example", rests_on={}, spec=getattr(spec, "SPEC_REV", ""))
    return None


GUIDE = """# Editing {name}

{doc}

Units are inches and degrees. Every part is drawn where it sits in the module, so there are no transforms to apply: `package.json` lists where each one is.
The source is the drawing. The STEP files are what it made, for looking at and for mating.

1. This is code from somebody else. Read `{section}` and `spec.py` before running them.
2. Install Python {py} or newer, then `python3 -m pip install build123d=={b3d} matplotlib`, and get AI-Gineer {ver} (its `lib` folder). Then, in this folder:
   `export AIGINEER_LIB=<path to skills/ai-gineer/lib> PYTHONPATH=$AIGINEER_LIB`
{needs}3. `FEATURES.md` says where each feature is controlled, what else it moves, and what to look at again.
4. Try a value. This draws a copy in `.try/` and compares it with the accepted part, and touches nothing else:
   `{try_}`
5. Keep it with `python3 -m aigineer.edit accept {section} .try/patch.json`, or take it back later with `undo` in place of `accept`.
6. `python3 {section}` makes a release: the full check, STEP files and a report, in `out/`.
{review}
To add a feature: write a function that draws only its cutter or boss, from named numbers in `spec.py`, give it `@feature("name", does=, datum=, check=)`, and pass it to
the last stage of the part. Then set `CHANGE` in `spec.py`: which part, from which accepted file, and the zones it may touch. Anything outside them fails the check.

If two people edited it, merge `spec.py` as text, then try and export again: a merge that reads well can still be a part that doesn't work. Never merge STEP files. If somebody
changed a STEP file by hand, the next export keeps their file beside the release and says so; put their change into the source.
"""


def pack(section, to, with_vendor=False, keep_review=False, spec_name="spec.py", zipped=False):
    """-> the manifest, also written to <to>/package.json"""
    from .edit import EditError, _load
    here, sec = os.path.dirname(os.path.abspath(section)), os.path.basename(section); to = os.path.abspath(to)
    if os.path.exists(to) and os.listdir(to):
        raise EditError(f"{to} is not empty: pack into a new folder")
    files = sources(section); text = {f: open(os.path.join(here, f), encoding="utf-8").read() for f in files}; left = []
    if spec_name in text:
        others = [f for f in os.listdir(here) if f.startswith("sec_") and f.endswith(".py") and f not in files]
        text[spec_name], left = slice_spec(text[spec_name], [t for f, t in text.items() if f != spec_name], () if keep_review else REVIEW, whole=not others)
    os.makedirs(to, exist_ok=True)
    for f, t in text.items():
        open(os.path.join(to, f), "w", encoding="utf-8").write(t)
    needs = []
    for w in _named_steps(text.values(), here):
        a = os.path.join(here, w)
        if w.split("/")[0] != "accepted" and not with_vendor:          # only what was accepted here is known to be ours
            needs.append(dict(file=w, sha256=sha(a), why="a bought part's model, or a file nobody put in accepted/: get it from its maker, or ask the sender")); continue
        os.makedirs(os.path.dirname(os.path.join(to, w)), exist_ok=True); shutil.copy2(a, os.path.join(to, w))
    rel, old, kept_out = os.path.join(here, "out"), None, []
    with tempfile.TemporaryDirectory() as t:                          # built in a copy with nothing cached, and with the sender's vendor files if it needs them
        w = os.path.join(t, "w"); shutil.copytree(to, w)
        for n in needs:
            os.makedirs(os.path.dirname(os.path.join(w, n["file"])), exist_ok=True); shutil.copy2(os.path.join(here, n["file"]), os.path.join(w, n["file"]))
        d, root, log = _build(os.path.join(w, sec), os.path.join(t, "cache"), rel)
        if d and os.path.exists(os.path.join(root, "FEATURES.md")):
            shutil.copy2(os.path.join(root, "FEATURES.md"), to)
    if d is None:
        built = "NO: " + (log.strip().splitlines() or ["it said nothing"])[-1][:200]
    elif d["moved_parts"] is None:
        built = "it builds, and there is no release beside the source to compare it with"
    else:
        built = "yes: every part came out as released" if not d["moved_parts"] else f"NO: {', '.join(d['moved_parts'])} differ from the release"
    for name in {m for m in os.listdir(rel)} if os.path.isdir(rel) else ():
        mf = os.path.join(rel, name, "manifest.json")
        if d and name == d["module"] and os.path.isfile(mf):
            old = json.load(open(mf)); theirs = {p for p, i in d["where"].items() if i["src"].startswith("vendor STEP")} if not with_vendor else set()
            for r, i in old.get("files", {}).items():
                if theirs and r.lower().endswith(STEPS) and ("/" not in r or any(k.split(" ")[0] in theirs and v["file"] == r for k, v in old["parts"].items())):
                    kept_out.append(r); continue
                if r.lower().endswith(STEPS) and os.path.isfile(os.path.join(rel, name, r)):
                    if sha(os.path.join(rel, name, r)) != i["sha256"]:
                        raise EditError(f"{r} is not the file that was released: somebody changed it. Settle that before sending it on")
                    os.makedirs(os.path.dirname(os.path.join(to, "step", r)), exist_ok=True); shutil.copy2(os.path.join(rel, name, r), os.path.join(to, "step", r))
    spec = _load(os.path.join(to, spec_name)) if spec_name in text else None; ex = example(spec) if spec else None; v = _versions()
    if ex:
        os.makedirs(os.path.join(to, "patches")); json.dump(ex, open(os.path.join(to, "patches", "example.json"), "w"), indent=1)
    doc = (ast.get_docstring(ast.parse(text.get(spec_name, text[sec]))) or "").strip()
    try_ = f"python3 -m aigineer.edit try {sec} patches/example.json" if ex else f"python3 -m aigineer.edit try {sec} --set NAME.key=2mm   (EDIT in spec.py lists no value yet)"
    need = "".join(f"   It also needs `{n['file']}` ({n['why']}). Without it the build stops.\n" for n in needs)
    open(os.path.join(to, "EDITING.md"), "w").write(GUIDE.format(name=d["module"] if d else sec, doc=doc, section=sec, py=".".join(v["python"].split(".")[:2]), b3d=v.get("build123d", "?"), ver=v.get("ai-gineer", ""), needs=need, try_=try_,
                                                                 review="   The sender's review tables (what was questioned, by whom) are not in here, so the full check will ask for a challenge list. Ask for theirs, or write your own.\n" if "CHALLENGES" in left else ""))
    man = dict(module=d and d["module"], revision=getattr(spec, "SPEC_REV", ""), section=sec, units="in, deg; one frame for the module", builds_from_here=built, complete=not needs and built.startswith(("yes", "it builds")),
               needs=needs, versions=v, left_out=dict(spec_entries=left, released_files=kept_out, why="another section's numbers, a review table, or a file with a maker's body in it"), where=d and d["where"],
               files={os.path.relpath(os.path.join(r, f), to): sha(os.path.join(r, f)) for r, _, fs in os.walk(to) for f in sorted(fs)})
    json.dump(man, open(os.path.join(to, "package.json"), "w"), indent=1)
    open(to + ".review.md", "w").write(review(to, man))
    if zipped:
        with zipfile.ZipFile(to + ".zip", "w", zipfile.ZIP_DEFLATED) as z:
            for f in [*man["files"], "package.json"]:
                z.write(os.path.join(to, f), os.path.join(os.path.basename(to), f))
    return man


def review(folder, man):
    """what somebody has to read before this goes to anyone: every file, and everything in it that is words and not code"""
    import io, re, tokenize
    L = [f"# Read this before {os.path.basename(folder)} goes to anyone", "", "It isn't in the package. Look for names, prices, plans, other projects and anything that isn't yours to share.", "", "## Files", ""]
    L += [f"- {f} ({os.path.getsize(os.path.join(folder, f))} bytes)" for f in man["files"]]
    for f in [x for x in man["files"] if x.endswith(".py")]:
        L += ["", f"## Words in {f}", ""]
        for t in tokenize.generate_tokens(io.StringIO(open(os.path.join(folder, f), encoding="utf-8").read()).readline):
            if t.type == tokenize.COMMENT or (t.type == tokenize.STRING and len(re.findall(r"[A-Za-z]{2,}", t.string)) > 1):
                L += [f"- line {t.start[0]}: " + " ".join(t.string.strip().split())]
    return "\n".join(L) + "\n"


def verify(folder):
    """what is no longer as packed, in words. What building it made (out, .try, caches) isn't counted"""
    man = json.load(open(os.path.join(folder, "package.json"))); out = []
    made = {"out", ".try", "__pycache__", ".aigineer_cache", "out.outside", "out.before"}; known = {*man["files"], "package.json", *(n["file"] for n in man["needs"])}
    for r, ds, fs in os.walk(folder):
        ds[:] = [d for d in ds if d not in made]
        out += [f"{x} wasn't in the package" for x in sorted(os.path.relpath(os.path.join(r, f), folder) for f in fs) if x not in known]
    for f, h in man["files"].items():
        p = os.path.join(folder, f)
        out += [f"{f} is missing"] if not os.path.isfile(p) else [f"{f} was changed"] if sha(p) != h else []
    return out + [f"{n['file']} is still needed" if not os.path.isfile(os.path.join(folder, n["file"])) else f"{n['file']} is not the version this was made with"
                  for n in man["needs"] if not os.path.isfile(os.path.join(folder, n["file"])) or sha(os.path.join(folder, n["file"])) != n["sha256"]]


def main(a=None):
    from .edit import EditError
    P = argparse.ArgumentParser(prog="python3 -m aigineer.handoff"); P.add_argument("do", choices=("pack", "verify")); P.add_argument("what"); P.add_argument("--to", default="handoff")
    P.add_argument("--zip", action="store_true"); P.add_argument("--with-vendor", action="store_true"); P.add_argument("--keep-review", action="store_true"); P.add_argument("--spec", default="spec.py")
    o = P.parse_args(a)
    try:
        if o.do == "verify":
            bad = verify(o.what); print("\n".join(bad) or "every file is as packed"); return 1 if bad else 0
        m = pack(o.what, o.to, o.with_vendor, o.keep_review, o.spec, o.zip)
    except (EditError, OSError, ValueError) as e:
        print("STOPPED:", e); return 2
    print(f"{o.to}: {len(m['files'])} files. Builds from its own folder: {m['builds_from_here']}. {'Complete' if m['complete'] else 'NOT COMPLETE'}"
          + (f"; still needs {', '.join(n['file'] for n in m['needs'])}" if m["needs"] else ""))
    print("Left out of the SPEC:", ", ".join(m["left_out"]["spec_entries"]) or "nothing")
    if m["left_out"]["released_files"]:
        print("Left out because a maker's body is in them:", ", ".join(m["left_out"]["released_files"]))
    print(f"NOT READY TO SEND until somebody has read {o.to.rstrip('/')}.review.md: comments, notes and names go in as written")
    return 0 if not m["builds_from_here"].startswith("NO") else 1


if __name__ == "__main__":
    sys.exit(main())

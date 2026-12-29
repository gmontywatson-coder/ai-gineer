"""Exact geometry identity, and geometry properties measured once per shape revision.

The old fingerprint was volume, area, bounding box, centre of mass and face count. Move four symmetric holes and none of
those change, so two different plates could share one id, and a cached check or detail stage made for one could be handed
to the other. An id has to be made from the geometry itself.

exact(shape) hashes the shape's full boundary representation (BREP text: every surface, curve, trimming curve, vertex,
tolerance, orientation and placement, to 15 significant digits) with the display mesh left out and with OpenCascade's
bookkeeping flags (Free, Modified, Checked) masked, because meshing a body for a picture flips one of them. So:
- any geometric or tolerance change, however symmetric, gives a new id;
- the same build gives the same id in another process, and after a mesh, a check or a change of name or color;
- a save and load can move a direction vector's last digit (the kernel makes it unit length again as it reads), so
  snapshot() gives a body the way every later load will see it, after proving that is all that moved;
- the same body reached by a different modelling route or placement chain may get a different id. That costs one needless
  recheck and can never hide a change, which is the side to be wrong on.

bbox, volume, area and the other measured facts are kept on the shape object together with the id of the geometry they were
measured on, and are used again only while the shape still has that id. A shape that is replaced, moved, relocated or edited in
place, through this object or any other that shares its kernel body, is measured again."""
import hashlib, io, re

SCHEME = "brep-text-1"              # part of every cache key: a change here throws old caches away
_FLAGS = re.compile(rb"(?m)^[01]{3}([01]{4})$")
STATS = dict(exact=0, exact_reused=0, props=0, props_reused=0)


def _brep_text(shape):
    from build123d import export_brep
    f = io.BytesIO()
    try:
        export_brep(shape, f, triangulation=False)
    except TypeError:                                  # build123d that has no triangulation switch
        return _kernel_text(shape)
    return f.getvalue()


def _kernel_text(shape):
    """The same text straight from the kernel, for build123d versions whose export_brep always writes the mesh."""
    try:
        from OCP.BRepTools import BRepTools
        from OCP.TopTools import TopTools_FormatVersion as FV
        f = io.BytesIO()
        BRepTools.Write_s(shape.wrapped, f, False, False, FV.TopTools_FormatVersion_VERSION_1)
        return f.getvalue()
    except ImportError as e:
        raise RuntimeError("cannot write this shape without its display mesh; update build123d") from e


def brep_digest(shape):
    """Uncached: the id of a shape's exact geometry and placement."""
    data = _brep_text(shape)
    i = data.find(b"TShapes")
    if i < 0:
        raise RuntimeError("BREP text has no TShapes section: cannot fingerprint this shape")
    head, body = data[:i], _FLAGS.sub(rb"000\1", data[i:])
    h = hashlib.sha256(SCHEME.encode())
    h.update(head); h.update(body)
    return h.hexdigest()[:24]


def shape_bytes(shape):
    """The shape as binary BREP: exact doubles, no display mesh."""
    from build123d import export_brep
    f = io.BytesIO()
    export_brep(shape, f, binary=True, triangulation=False)
    return f.getvalue()


def from_bytes(data):
    from build123d import import_brep
    return import_brep(io.BytesIO(data), binary=True)


def snapshot(shape):
    """(bytes, id of what those bytes load as). Raises if loading them does not give the same geometry back."""
    def make():
        data = shape_bytes(shape)
        back = from_bytes(data)
        rid = brep_digest(back)
        if rid != exact(shape) and not same_numbers(_brep_text(shape), _brep_text(back)):
            raise RuntimeError("this shape does not survive a save and load, so it can't be checked in a worker or cached")
        return data, rid
    return _get(shape, "snapshot", make)


def same_numbers(a, b, tol=1e-11):
    """Two BREP texts that say the same thing: every word alike, every number within tol (absolute, or relative above 1)."""
    a, b = a.split(), b.split()
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if x != y:
            try:
                p, q = float(x), float(y)
            except ValueError:
                return False
            if len(x) == 7 and len(y) == 7 and x[3:] == y[3:] and set(x + y) <= set(b"01"):
                continue                               # the kernel's bookkeeping flags
            if abs(p - q) > tol * max(1.0, abs(p)):
                return False
    return True


class hold:
    """with hold(): facts already measured on a shape are used again without looking at the shape. Only for code that has the
    shapes to itself for that long (a check worker, which loaded its own copies; one pass of a check that compares every
    part's id again before it reports). On the way in and out, everything known counts as unproven until the shape is
    fingerprinted again."""
    on, turn = 0, 0

    def __enter__(self):
        if not hold.on:
            hold.turn += 1
        hold.on += 1

    def __exit__(self, *_):
        hold.on -= 1
        if not hold.on:
            hold.turn += 1


def _memo(shape):
    """What is known about exactly this kernel body, placement and orientation. The Python object, and even the kernel handle,
    can stay the same while something edits the body in place (a widened tolerance, a moved face), so outside hold() the
    geometry is fingerprinted every time (a few ms), and everything measured on the old geometry is dropped with it."""
    w = shape.wrapped
    m = shape.__dict__.get("_aig_memo")
    if m is not None and m["of"].IsEqual(w):
        if hold.on and m["turn"] == hold.turn:
            return m
        i = brep_digest(shape)
        if m.get("id") == i:
            m["turn"] = hold.turn
            return m
        if m.get("near_mesh") is not None:             # the display mesh on the body belongs to the old geometry
            from .kernel import cls
            cls("BRepTools", "BRepTools").Clean_s(w)
    else:
        i = None if hold.on else brep_digest(shape)
    # an independent handle: moving the shape in place later changes w, not this copy
    m = dict(of=w.Located(w.Location()), turn=hold.turn)
    if i:
        STATS["exact"] += 1
        m["id"] = i
    shape.__dict__["_aig_memo"] = m
    return m


def _get(shape, key, fn):
    m = _memo(shape)
    if key in m:
        STATS["exact_reused" if key == "id" else "props_reused"] += 1
        return m[key]
    STATS["exact" if key == "id" else "props"] += 1
    m[key] = v = fn()
    return v


def exact(shape):
    """Id of the shape's exact geometry, 24 hex characters. Never a remembered one, except inside hold()."""
    return _get(shape, "id", lambda: brep_digest(shape))


def bbox(shape):
    return _get(shape, "bbox", shape.bounding_box)


def volume(shape):
    return _get(shape, "volume", lambda: shape.volume)


def area(shape):
    return _get(shape, "area", lambda: shape.area)


def center_of_mass(shape):
    from build123d import CenterOf
    return _get(shape, "com", lambda: shape.center(CenterOf.MASS))


def kernel_id():
    """Versions of everything that turns code into geometry: the CAD kernel's own version, its Python binding,
    build123d, numpy, scipy and Python. A cached result made on one kernel is never reused on another."""
    global _KERNEL
    if _KERNEL is None:
        import sys
        from importlib import metadata
        v = ["py%d.%d" % sys.version_info[:2]]
        for d in ("build123d", "nanocct", "cadquery-ocp", "cadquery-ocp-novtk", "cadquery-ocp-proxy", "numpy", "scipy"):
            try:
                v.append(f"{d}={metadata.version(d)}")
            except metadata.PackageNotFoundError:
                pass
        _KERNEL = ";".join(v)
    return _KERNEL


_KERNEL = None

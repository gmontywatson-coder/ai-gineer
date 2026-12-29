"""The CAD kernel's own classes, whichever Python binding is installed (OCP up to build123d 0.14, nanocct from 0.15).
Library code that needs a kernel class asks here. A missing class raises: a check that can't reach the kernel has not
been done, and must say so instead of returning "no problem found"."""
import importlib


def cls(module, name):
    err = None
    for root in ("OCP", "nanocct"):
        try:
            return getattr(importlib.import_module(f"{root}.{module}"), name)
        except (ImportError, AttributeError) as e:
            err = e
    raise ImportError(f"the CAD kernel class {module}.{name} is not available in this Python") from err


def limit_threads(n):
    """Cap the kernel's own thread pool (booleans ask for one thread per core): check workers run one core each."""
    pool = cls("OSD", "OSD_ThreadPool").DefaultPool_s()
    pool.Init(max(0, int(n) - 1))                      # the calling thread works too
    pool.SetNbDefaultThreadsToLaunch(max(1, int(n)))


class Rays:
    """Rays against one shape, loaded once. Same kernel intersector, tolerance and hits as
    Shape.find_intersection_points; that call sets the whole shape up again for every single ray."""

    def __init__(self, shape, tol=1e-6):
        self._it = cls("BRepIntCurveSurface", "BRepIntCurveSurface_Inter")()
        self._it.Load(shape.wrapped, tol)
        gp = lambda n: cls("gp", n)                    # noqa: E731
        self._pnt, self._dir, self._lin = gp("gp_Pnt"), gp("gp_Dir"), gp("gp_Lin")
        self._ad = cls("GeomAdaptor", "GeomAdaptor_Curve")
        self._line = cls("Geom", "Geom_Line")

    def along(self, q, d):
        """Signed distances from q along unit vector d to every surface the line through q crosses, sorted."""
        ln = self._line(self._pnt(q.X, q.Y, q.Z), self._dir(d.X, d.Y, d.Z))
        it = self._it
        it.Init(self._ad(ln))
        out = []
        while it.More():
            p = it.Pnt()
            out.append((p.X() - q.X) * d.X + (p.Y() - q.Y) * d.Y + (p.Z() - q.Z) * d.Z)
            it.Next()
        out.sort()
        return out


class Inside:
    """Point-in-solid test against one shape, loaded once. Same classifier and tolerance as Shape.is_inside."""

    def __init__(self, shape, tol=1e-6):
        self._c = cls("BRepClass3d", "BRepClass3d_SolidClassifier")(shape.wrapped)
        self._tol = tol
        self._pnt = cls("gp", "gp_Pnt")
        self._in = cls("TopAbs", "TopAbs_State").TopAbs_IN

    def __call__(self, p):
        self._c.Perform(self._pnt(p.X, p.Y, p.Z), self._tol)
        return self._c.State() == self._in or self._c.IsOnAFace()

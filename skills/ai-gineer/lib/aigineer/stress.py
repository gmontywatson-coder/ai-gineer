"""Finite-element stress check on the real shape: linear static, quadratic tetrahedra. Inches, lbf, psi.

Why it exists: hand sizing (strength.py) is right for a beam or a tooth. A bracket with a pocket, a fork with a
fillet or a housing with a boss is not a beam, and its weak spot is where the hand calc has no term. This runs the
load case the user confirmed (SPEC LOADS) on the part as built and reports the stress, the deflection and the
safety factor. It doubts its own answer the same way it doubts a given:
- It reruns on a finer mesh. If the peak moves more than CONVERGE, the number is not settled: it says so.
- It splits the peak into "at a support or load face" and "in the body". A peak right at a fixture or a point
  load is usually a modeling artifact (the real joint is not infinitely stiff); a peak in the body is real.
  The safety factor uses the body peak, and a support peak above it is listed for the user to look at.
- When a hand calc is given, it compares. A big disagreement means one of the two models is wrong.

Needs gmsh and scikit-fem (pip install gmsh scikit-fem). Without them, fea() returns None and says so: the build
falls back to the hand calc and the report must say the stress run was skipped.

Usage:
    from aigineer.stress import fea, on_plane, near, cylinder
    r = fea(part.shape, "6061-T6",
            fixed=[cylinder((0, 0, 0), (0, 0, 1), 0.25)],          # the bolt holes that hold it
            loads=[(on_plane("x", 3.0), (0, 0, -150))],           # 150 lbf down on the end face
            hand=cantilever_stress(150, 3.0, 0.75, 0.25))          # optional cross-check
    r.apply(part)              # sets part.sf from the body peak and adds the summary to part.note
    print(r.summary())

Selectors pick faces of the solid by geometry, so they survive a rebuild: on_plane(axis, value), near(point),
cylinder(axis_point, axis_dir, radius), or box(lo, hi). A selector may also be a build123d Face from the part.
Loads are a total force vector (lbf) spread evenly over the selected faces. Torque: pass a couple as two
opposite forces, or model the shaft. Everything is linear and small-deflection: no contact, no plasticity,
no buckling. Thin long members in compression need a buckling check (strength.py or by hand).
"""
import math, os, tempfile
from dataclasses import dataclass, field

from .strength import YIELD_PSI, E_PSI

POISSON = {"6061-T6": 0.33, "7075-T6": 0.33, "4140 HT 28-32 HRC": 0.29, "4140 annealed": 0.29, "17-4 H900": 0.27,
           "1018": 0.29, "Ti-6Al-4V": 0.34, "Ti-6Al-4V LPBF": 0.34, "AZ91D": 0.35, "PA12 SLS": 0.40,
           "SAE 841": 0.30, "alloy steel screw (12.9)": 0.29}
CONVERGE = 0.10        # peak change between meshes above this = not converged (review)
HAND_BAND = (0.5, 2.0) # FEA / hand-calc ratio outside this = the two disagree (review)
SUPPORT_RING = 1       # element layers next to a fixed or loaded face counted as "at the support"


def available():
    try:
        import gmsh, skfem  # noqa
        return True
    except Exception:
        return False


# ------------------------------------------------------------------------------------------------- selectors
def on_plane(axis, value, tol=1e-3):
    i = "xyz".index(axis)
    def f(s):
        return abs(s["lo"][i] - value) < tol and abs(s["hi"][i] - value) < tol
    f.desc = f"faces on {axis}={value:g}"
    return f


def near(point, tol=0.05):
    def f(s):
        return math.dist(s["c"], point) < tol
    f.desc = f"faces centered within {tol:g} of {tuple(round(v, 3) for v in point)}"
    return f


def box(lo, hi):
    def f(s):
        return all(lo[i] - 1e-6 <= s["lo"][i] and s["hi"][i] <= hi[i] + 1e-6 for i in range(3))
    f.desc = f"faces inside box {lo}..{hi}"
    return f


def cylinder(axis_point, axis_dir, radius, tol=2e-3):
    """Cylindrical faces (holes, bores, pins) of this radius on this axis. Any axial position."""
    import numpy as np
    a = np.array(axis_point, float); d = np.array(axis_dir, float); d /= np.linalg.norm(d)
    def f(s):
        if s["type"] != "Cylinder":
            return False
        pts = s["pts"]
        v = pts - a
        r = np.linalg.norm(v - np.outer(v @ d, d), axis=1)
        return bool(np.all(np.abs(r - radius) < tol))
    f.desc = f"cylinder r={radius:g} on axis {tuple(axis_point)}->{tuple(axis_dir)}"
    return f


def _face_selector(face):
    c = face.center()
    area = face.area
    def f(s):
        return math.dist(s["c"], (c.X, c.Y, c.Z)) < 1e-3 and abs(s["area"] - area) < 1e-4 * max(area, 1e-6)
    f.desc = f"face at {tuple(round(v, 3) for v in (c.X, c.Y, c.Z))}"
    return f


# ---------------------------------------------------------------------------------------------------- result
@dataclass
class FEAResult:
    material: str
    yield_psi: float
    body_vm: float              # peak von Mises away from supports and load faces (psi)
    support_vm: float           # peak von Mises next to supports or load faces (psi)
    max_disp: float             # peak displacement (in)
    n_elems: int
    coarse_body_vm: float = None
    converge: float = None      # relative change of body peak, coarse to fine
    hand: float = None
    peak_at: tuple = None
    flags: list = field(default_factory=list)
    vtu: str = ""

    @property
    def sf(self):
        return self.yield_psi / self.body_vm if self.body_vm > 0 else float("inf")

    def summary(self):
        s = (f"fea: {self.material}, body peak {self.body_vm:,.0f} psi at "
             f"{tuple(round(float(v), 3) for v in self.peak_at)}, SF {self.sf:.2f} on yield {self.yield_psi:,.0f}, "
             f"max deflection {self.max_disp:.4f} in, {self.n_elems} elements")
        if self.converge is not None:
            s += f", mesh change {self.converge * 100:.0f}%"
        if self.hand:
            s += f", hand calc {self.hand:,.0f} psi (FEA/hand {self.body_vm / self.hand:.2f})"
        if self.support_vm > self.body_vm:
            s += f", support peak {self.support_vm:,.0f} psi"
        return s

    def apply(self, part):
        """Put the result on the Part: sf from the body peak, the summary and every flag in the note."""
        part.sf = self.sf
        bits = [self.summary()] + self.flags
        part.note = (part.note + "; " if part.note else "") + "; ".join(bits)
        part.fea = self
        return part


# ---------------------------------------------------------------------------------------------------- solver
def _surfaces(gmsh):
    import numpy as np
    out = {}
    for _, tag in gmsh.model.getEntities(2):
        lo = gmsh.model.getBoundingBox(2, tag)
        c = gmsh.model.occ.getCenterOfMass(2, tag)
        area = gmsh.model.occ.getMass(2, tag)
        typ = gmsh.model.getType(2, tag)
        _, coords, _ = gmsh.model.mesh.getNodes(2, tag, includeBoundary=True)
        pts = np.array(coords).reshape(-1, 3) if len(coords) else np.zeros((0, 3))
        out[tag] = dict(lo=lo[:3], hi=lo[3:], c=c, area=area, type=typ, pts=pts)
    return out


def _mesh(shape, lc):
    import gmsh, numpy as np
    from build123d import export_brep
    path = os.path.join(tempfile.mkdtemp(), "part.brep")
    export_brep(shape, path)
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.add("p")
        gmsh.model.occ.importShapes(path)
        gmsh.model.occ.synchronize()
        gmsh.option.setNumber("Mesh.CharacteristicLengthMax", lc)
        gmsh.option.setNumber("Mesh.CharacteristicLengthMin", lc / 4)
        gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 12)
        gmsh.model.mesh.generate(3)
        surfs = _surfaces(gmsh)
        tags, coords, _ = gmsh.model.mesh.getNodes()
        idx = {int(t): i for i, t in enumerate(tags)}
        X = np.array(coords).reshape(-1, 3)
        types, _, enodes = gmsh.model.mesh.getElements(3)
        tets = np.array(enodes[list(types).index(4)], dtype=np.int64).reshape(-1, 4)
        tets = np.vectorize(idx.get)(tets)
        surf_nodes = {}
        for tag in surfs:
            nt, _, _ = gmsh.model.mesh.getNodes(2, tag, includeBoundary=True)
            surf_nodes[tag] = {idx[int(t)] for t in nt}
    finally:
        gmsh.finalize()
    used = np.unique(tets)                         # drop nodes not used by any tet (orphans from 2D-only entities)
    remap = -np.ones(len(X), dtype=np.int64); remap[used] = np.arange(len(used))
    X = X[used]; tets = remap[tets]
    surf_nodes = {k: {int(remap[i]) for i in v if remap[i] >= 0} for k, v in surf_nodes.items()}
    return X, tets, surfs, surf_nodes


def _pick(surfs, sel):
    f = sel if callable(sel) else _face_selector(sel)
    hits = [t for t, s in surfs.items() if f(s)]
    if not hits:
        raise ValueError(f"selector matched no face: {getattr(f, 'desc', f)}")
    return hits


def _solve(shape, material, fixed, loads, lc, write_vtu=""):
    import numpy as np
    from skfem import MeshTet, ElementTetP2, ElementVector, Basis, FacetBasis, asm, solve, condense, LinearForm
    from skfem.models.elasticity import linear_elasticity, lame_parameters
    X, tets, surfs, surf_nodes = _mesh(shape, lc)
    m = MeshTet(X.T, tets.T)
    E, nu = E_PSI[material], POISSON.get(material, 0.3)
    e = ElementVector(ElementTetP2())
    ib = Basis(m, e)
    K = asm(linear_elasticity(*lame_parameters(E, nu)), ib)

    bf = m.boundary_facets()
    ft = m.facets[:, bf]                                      # (3, nbf) vertex ids of boundary facets

    def facets_of(tags):
        nodes = set().union(*(surf_nodes[t] for t in tags))
        keep = np.array([all(int(v) in nodes for v in ft[:, j]) for j in range(ft.shape[1])], dtype=bool)
        return bf[keep]

    fixed_facets, load_facets = [], []
    for sel in fixed:
        fixed_facets.append(facets_of(_pick(surfs, sel)))
    fixed_facets = np.unique(np.concatenate(fixed_facets))
    f = np.zeros(K.shape[0])
    for sel, vec in loads:
        fac = facets_of(_pick(surfs, sel))
        load_facets.append(fac)
        fb = FacetBasis(m, e, facets=fac)
        area = asm(LinearForm(lambda v, w: v[0]), fb).sum()   # = face area (P2 partition of unity, x part)
        t = np.array(vec, float) / area                       # uniform traction, psi

        @LinearForm
        def trac(v, w):
            return t[0] * v[0] + t[1] * v[1] + t[2] * v[2]
        f += asm(trac, fb)
    load_facets = np.unique(np.concatenate(load_facets))
    D = ib.get_dofs(fixed_facets).all()
    u = solve(*condense(K, f, D=D))

    # stress at quadrature points
    du = ib.interpolate(u).grad                               # (3, 3, nel, nqp)
    eps = 0.5 * (du + du.transpose(1, 0, 2, 3))
    lam, mu = lame_parameters(E, nu)
    tr = eps[0, 0] + eps[1, 1] + eps[2, 2]
    s = 2 * mu * eps
    for i in range(3):
        s[i, i] += lam * tr
    vm = np.sqrt(0.5 * ((s[0, 0] - s[1, 1]) ** 2 + (s[1, 1] - s[2, 2]) ** 2 + (s[2, 2] - s[0, 0]) ** 2)
                 + 3 * (s[0, 1] ** 2 + s[1, 2] ** 2 + s[0, 2] ** 2))
    vm_el = vm.max(axis=1)

    # elements touching a support or a load face, grown SUPPORT_RING layers
    near_v = set(np.unique(m.facets[:, np.concatenate([fixed_facets, load_facets])]).tolist())
    t2v = m.t
    mask = np.zeros(m.t.shape[1], dtype=bool)
    for _ in range(SUPPORT_RING):
        hit = np.isin(t2v, list(near_v)).any(axis=0)
        mask |= hit
        near_v |= set(np.unique(t2v[:, hit]).tolist())
    body = vm_el[~mask] if (~mask).any() else vm_el
    sup = vm_el[mask].max() if mask.any() else 0.0
    i_body = np.where(~mask)[0][body.argmax()] if (~mask).any() else int(vm_el.argmax())
    peak_at = tuple(float(v) for v in m.p[:, m.t[:, i_body]].mean(axis=1))
    nd = ib.nodal_dofs if hasattr(ib, "nodal_dofs") else None
    disp = u[ib.nodal_dofs].reshape(3, -1) if nd is not None else u.reshape(-1, 3).T
    if write_vtu:
        try:
            import meshio
            meshio.write(write_vtu, meshio.Mesh(m.p.T, [("tetra", m.t.T)],
                                                point_data={"u": disp[:, :m.p.shape[1]].T},
                                                cell_data={"von_mises": [vm_el]}))
        except Exception:
            write_vtu = ""
    return dict(body=float(body.max()), sup=float(sup), disp=float(np.linalg.norm(disp, axis=0).max()),
                n=int(m.t.shape[1]), at=peak_at, vtu=write_vtu)


def fea(shape, material, fixed, loads, lc=None, hand=None, refine=True, vtu=""):
    """Run the load case on the shape. material: a strength.YIELD_PSI grade. fixed: selectors held in place.
    loads: [(selector, (Fx, Fy, Fz) lbf)]. lc: element size (in); default from the part's thinnest box side.
    hand: the hand-calc stress (psi) for the same spot, to cross-check. vtu: path to save the field for a viewer.
    Returns FEAResult, or None when gmsh/scikit-fem are missing (say so in the report)."""
    if not available():
        return None
    if material not in YIELD_PSI or material not in E_PSI:
        raise ValueError(f"{material}: add its yield and modulus to strength.py first (with a source tag)")
    bb = shape.bounding_box()
    dims = sorted([bb.size.X, bb.size.Y, bb.size.Z])
    if lc is None:
        t_est = 2.0 * shape.volume / max(shape.area, 1e-9)     # typical wall for plate-like parts
        lc = max(min(dims[0] / 2.0, dims[2] / 12.0, t_est / 2.0), dims[2] / 80.0)
    first = _solve(shape, material, fixed, loads, lc, write_vtu="" if refine else vtu)
    res = first
    conv = None
    if refine:
        res = _solve(shape, material, fixed, loads, lc / 1.6, write_vtu=vtu)
        conv = abs(res["body"] - first["body"]) / max(res["body"], 1e-9)
    r = FEAResult(material, YIELD_PSI[material], res["body"], res["sup"], res["disp"], res["n"],
                  coarse_body_vm=first["body"] if refine else None, converge=conv, hand=hand,
                  peak_at=res["at"], vtu=res["vtu"])
    if conv is not None and conv > CONVERGE:
        r.flags.append(f"REVIEW: FEA peak moved {conv * 100:.0f}% on a finer mesh: not settled. Refine (lc=) or "
                       "check for a sharp inside corner, which has no finite peak until it gets a radius")
    if hand:
        ratio = r.body_vm / hand
        if not HAND_BAND[0] <= ratio <= HAND_BAND[1]:
            r.flags.append(f"REVIEW: FEA {r.body_vm:,.0f} psi vs hand calc {hand:,.0f} psi (ratio {ratio:.2f}): "
                           "one of the two models is wrong. Check the supports, the load faces and the hand-calc section")
    if r.support_vm > 1.5 * r.body_vm:
        r.flags.append(f"REVIEW: peak at a support or load face is {r.support_vm:,.0f} psi, above the body peak. Often an "
                       "artifact of a rigid fixture or a point load; if the real joint is that stiff, it is real")
    return r

"""stress.fea calls skfem.solve, whose default is a direct factorization: over ten minutes on the ribbed housing. Same matrices,
same loads, solved by preconditioned conjugate gradients instead with a diagonal preconditioner, four row blocks side by side.
Checked on a cantilever against both the direct solver and beam theory."""
import numpy as np, scipy.sparse.linalg as sl, scipy.sparse as sp, time
import skfem
LOG = []

def _ready():
    from aigineer import stress
    assert stress.available(), "no stress run without gmsh and scikit-fem (gmsh also needs the system's OpenGL libraries, libGLU and libXft on Linux)"

_direct = skfem.solve

def _pcg(A, b, rtol=1e-6, maxiter=20000):
    from concurrent.futures import ThreadPoolExecutor
    A = A.tocsr(); d = 1.0 / A.diagonal(); n = [0]
    cut = np.linspace(0, A.shape[0], 5).astype(int); blk = [A[i:j] for i, j in zip(cut, cut[1:])]; ex = ThreadPoolExecutor(4)
    mv = lambda v: np.concatenate(list(ex.map(lambda B: B @ v, blk)))
    Op = sl.LinearOperator(A.shape, mv, dtype=float)
    t = time.time()
    x, info = sl.cg(Op, b, rtol=rtol, maxiter=maxiter, M=sl.LinearOperator(A.shape, lambda v: d * v), callback=lambda _: n.__setitem__(0, n[0] + 1))
    res = np.linalg.norm(A @ x - b) / np.linalg.norm(b)
    LOG.append((A.shape[0], n[0], round(time.time() - t, 1), float(res)))
    if info: raise RuntimeError(f"cg did not converge: {info}, residual {res:.1e}")
    return x

def solve(A, b, x=None, I=None, solver=None, **k):
    y = _pcg(A, b)
    if x is None: return y
    out = np.array(x, dtype=float).copy(); out[I] = y
    return out

def on():
    _ready(); skfem.solve = solve
def off(): skfem.solve = _direct

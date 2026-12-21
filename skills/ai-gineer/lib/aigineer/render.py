"""Quick PNG previews so Claude can LOOK at what it built (read the PNG back) instead of CADing blind."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

COLORS = {"AL": "#b8c4cf", "FE": "#6d7378", "TI": "#9a8f7c", "MG": "#c9c2a8", "BRZ": "#c8963e", "PA12": "#3d3d3d",
          "PC": "#cfe8f7", "XYZ": "#e07b39", "RES": "#7aa6c2", "RUB": "#222222", "SC": "#4caf50"}


def render(mod, path, view="iso", tol=0.004, only=None, elev=None, azim=None):
    """only: list of part numbers to draw (close-up of one part); elev/azim override the view."""
    fig = plt.figure(figsize=(8, 8), dpi=110)
    ax = fig.add_subplot(111, projection="3d")
    allv = []
    for p in mod.parts:
        if only and p.pn not in only:
            continue
        verts, tris = p.shape.tessellate(tol, 0.3)
        V = [(v.X, v.Y, v.Z) for v in verts]
        allv += V
        polys = [[V[i] for i in t] for t in tris]
        pc = Poly3DCollection(polys, facecolor=COLORS.get(p.mat, "#999999"), edgecolor="none",
                              alpha=0.35 if p.mat == "SC" else 1.0)
        ax.add_collection3d(pc)
    xs, ys, zs = zip(*allv)
    cx, cy, cz = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, (max(zs) + min(zs)) / 2
    r = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)) / 2
    ax.set_xlim(cx - r, cx + r); ax.set_ylim(cy - r, cy + r); ax.set_zlim(cz - r, cz + r)
    ax.set_box_aspect((1, 1, 1))
    if view == "top":
        ax.view_init(elev=90, azim=-90)
    else:
        ax.view_init(elev=25, azim=-55)
    if elev is not None or azim is not None:
        ax.view_init(elev=elev if elev is not None else 25, azim=azim if azim is not None else -55)
    ax.set_xlabel("x in"); ax.set_ylabel("y in"); ax.set_zlabel("z in")
    ax.set_title(f"{mod.name} ({view}{' ' + ','.join(only) if only else ''})")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)

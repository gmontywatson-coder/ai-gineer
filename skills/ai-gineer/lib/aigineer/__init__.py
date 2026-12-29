"""aigineer: team CAD library for Claude (build123d, inches, global frame).
from aigineer import *  gives the helpers, the standards and Module/Part."""
from .standards import *          # noqa
from .geom import *               # noqa
from .profiles import use_profile  # noqa
from .gears import gear_dims, center_distance, mesh_extra, backlash_from_extra, spur_gear, simple_gear, simple_disk, mesh_phase, involute_outline  # noqa
from .pulleys import pulley, pulley_dims, belt_space_claim, belt_length, center_for_teeth  # noqa
from .hardware import screw, stock_length, washer, bearing, hex_shaft, add_bearing, vendor_step  # noqa
from .strength import *          # noqa
from .quality import part_issues, geometry_issues  # noqa
from .dfm import DFM, dfm_issues, fit_callout, position_callout  # noqa
from .parts import Part, Module   # noqa
from .onshape_vars import write_spec_variables  # noqa
from .stackup import Dim, stack   # noqa
from .joints import bolt_joint, bearing_life, thread   # noqa
from .drawing import drawing, drawing_issues   # noqa
from .stress import fea, on_plane, near, cylinder   # noqa
from .gearcheck import mesh   # noqa
from .buildcache import track, part_cache, safe_fillet, depends_on, build_log   # noqa
from .shapes import rounded_outline, rounded_face, rounded_prism, rounded_rect_pts, swoop, arc_path, finish, edge_kind, smoothness, zebra_png   # noqa
from .builds3d import viewer_asm, package_partdown, read_package, apply_package, write_frozen   # noqa

"""2D -> 3D helpers: rounded rectangles, extrusion, manifold booleans, and finding a flat panel on any STL."""
import manifold3d as mf
import numpy as np
import trimesh
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.ops import unary_union


def rounded_rect(w, h, r):
    r = max(0.0, min(r, w / 2 - 0.01, h / 2 - 0.01))
    return box(r, r, w - r, h - r).buffer(r, resolution=16) if r > 0 else box(0, 0, w, h)


def polygons(geom):
    if geom is None or geom.is_empty:
        return []
    if geom.geom_type == "Polygon":
        return [geom]
    return [g for g in getattr(geom, "geoms", []) if g.geom_type == "Polygon" and not g.is_empty]


def extrude(geom, z0, z1):
    out = []
    for g in polygons(geom):
        if g.area < 1e-3:
            continue
        m = trimesh.creation.extrude_polygon(g, z1 - z0)
        m.apply_translation([0, 0, z0])
        out.append(m)
    return out


def _to_manifold(m):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices, np.float32),
                               tri_verts=np.asarray(m.faces, np.uint32)))


def _from_manifold(man):
    out = man.to_mesh()
    return trimesh.Trimesh(out.vert_properties[:, :3], out.tri_verts, process=True)


def union(meshes):
    meshes = [m for m in meshes if m is not None and len(m.faces)]
    if not meshes:
        return None
    acc = _to_manifold(meshes[0])
    for m in meshes[1:]:
        acc = acc + _to_manifold(m)
    return _from_manifold(acc)


def difference(a, cutters):
    acc = _to_manifold(a)
    for m in cutters:
        acc = acc - _to_manifold(m)
    return _from_manifold(acc)


def panel_from_stl(path, face="bottom", margin=2.0):
    """Largest flat outward face at the bottom (or top) of an STL, shrunk by `margin`, moved to the origin.

    Use face="bottom" for a lid or base that prints face-down (its decorated face is on the build plate).
    """
    m = trimesh.load(path, force="mesh")
    sign = -1.0 if face == "bottom" else 1.0
    level = m.bounds[0][2] if face == "bottom" else m.bounds[1][2]
    sel = (m.face_normals[:, 2] * sign > 0.999) & (np.abs(m.triangles_center[:, 2] - level) < 0.05)
    tris = [Polygon(t[:, :2]) for t in m.triangles[sel]]
    region = unary_union([t.buffer(1e-4) for t in tris if t.area > 1e-9])
    if region.is_empty:
        raise SystemExit(f"no flat {face} face found in {path}")
    largest = max(polygons(region), key=lambda p: p.area)
    panel = Polygon(largest.exterior).buffer(-margin, join_style=1)
    panel = max(polygons(panel), key=lambda p: p.area)
    minx, miny, _, _ = panel.bounds
    return affinity.translate(panel, -minx, -miny)

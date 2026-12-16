"""Body triangles hidden under the shirt, so skin can't poke through the shirt when the arms are raised.

The body (14,517 vertices) and the T-shirt (1,151) are separate meshes that bend differently; with the arms
overhead the skin showed through the shirt at the shoulders and armpits (seen 11 Dec 2026). The standard fix
(MakeHuman's "delete verts" for clothes) is to not draw body skin that the shirt covers. A body vertex is covered
when a ray from it along its outward normal meets the shirt within REACH (in the rest pose); a triangle is hidden
when all three of its vertices are covered. The GLB is not changed: the page drops these triangles when it loads.
"""

import json
import struct

import numpy as np

REACH = 0.05     # metres outward from the skin to the shirt
BEHIND = 0.01    # skin already slightly outside the shirt in the rest pose still counts as covered
BODY, SHIRT = "Interpreter", "Interpreter.joepal_crude_t-shirt_female"


def _read_glb(path):
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[12:16])[0]
    gltf = json.loads(data[20:20 + n])
    bin0 = 20 + n + 8

    def accessor(i):
        a = gltf["accessors"][i]
        bv = gltf["bufferViews"][a["bufferView"]]
        comps = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        dtype = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[a["componentType"]]
        off = bin0 + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        size = np.dtype(dtype).itemsize
        stride = bv.get("byteStride", 0)
        if stride and stride != comps * size:
            raw = np.frombuffer(data, dtype="u1", count=a["count"] * stride, offset=off).reshape(a["count"], stride)
            return raw[:, :comps * size].copy().view(dtype).reshape(a["count"], comps)
        return np.frombuffer(data, dtype=dtype, count=a["count"] * comps, offset=off).reshape(a["count"], comps)

    meshes = {}
    for node in gltf["nodes"]:
        if "mesh" in node:
            prim = gltf["meshes"][node["mesh"]]["primitives"][0]
            meshes[node.get("name")] = {
                "pos": accessor(prim["attributes"]["POSITION"]).astype(float),
                "nrm": accessor(prim["attributes"]["NORMAL"]).astype(float),
                "tri": accessor(prim["indices"]).astype(np.int64).reshape(-1, 3),
            }
    return meshes


def ray_hits(origins, dirs, tri_pts, t_min, t_max, chunk=512):
    """For each ray, whether it meets any triangle at a distance in [t_min, t_max] (Moller-Trumbore)."""
    v0, v1, v2 = tri_pts[:, 0], tri_pts[:, 1], tri_pts[:, 2]
    e1, e2 = v1 - v0, v2 - v0
    hit = np.zeros(len(origins), bool)
    for s in range(0, len(origins), chunk):
        o, d = origins[s:s + chunk, None, :], dirs[s:s + chunk, None, :]
        p = np.cross(d, e2[None])
        det = np.einsum("rtk,tk->rt", p, e1)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        tv = o - v0[None]
        u = np.einsum("rtk,rtk->rt", tv, p) * inv
        q = np.cross(tv, e1[None])
        v = np.einsum("rtk,rtk->rt", np.broadcast_to(d, q.shape), q) * inv
        t = np.einsum("tk,rtk->rt", e2, q) * inv
        h = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= t_min) & (t <= t_max)
        hit[s:s + chunk] = h.any(axis=1)
    return hit


def hidden_body_triangles(glb_path, reach=REACH, behind=BEHIND):
    """Indices of body triangles covered by the shirt (empty if the avatar has no such meshes)."""
    meshes = _read_glb(glb_path)
    if BODY not in meshes or SHIRT not in meshes:
        return []
    body, shirt = meshes[BODY], meshes[SHIRT]
    nrm = body["nrm"] / np.maximum(np.linalg.norm(body["nrm"], axis=1, keepdims=True), 1e-9)
    tri_pts = shirt["pos"][shirt["tri"]]
    # only body vertices near the shirt's bounding box can be covered
    lo, hi = shirt["pos"].min(0) - reach, shirt["pos"].max(0) + reach
    near = np.all((body["pos"] >= lo) & (body["pos"] <= hi), axis=1)
    covered = np.zeros(len(body["pos"]), bool)
    idx = np.nonzero(near)[0]
    covered[idx] = ray_hits(body["pos"][idx], nrm[idx], tri_pts, -behind, reach)
    return np.nonzero(covered[body["tri"]].all(axis=1))[0].tolist()

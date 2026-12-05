"""Read-only: dumps the rig's bone constraints, drivers and empties to rig_dump.json
next to the .blend file. Does NOT modify anything in the scene.

Usage: open the .blend, Blender > Scripting tab > Text > Open this file > Run Script.
Output (rig_dump.json) is git-ignored.
"""
import bpy, json, mathutils

ARMATURE_NAME = "Armature"
OUT = bpy.path.abspath("//rig_dump.json")


def val(v):
    if isinstance(v, bpy.types.ID):
        return f"<{type(v).__name__}:{v.name}>"
    if isinstance(v, (mathutils.Vector, mathutils.Euler, mathutils.Quaternion, mathutils.Color)):
        return [round(x, 5) for x in v]
    if isinstance(v, mathutils.Matrix):
        return [[round(x, 5) for x in row] for row in v]
    if isinstance(v, float):
        return round(v, 5)
    if isinstance(v, (int, str, bool)) or v is None:
        return v
    if isinstance(v, (set, frozenset)):
        return sorted(v)
    try:
        return [val(x) for x in v]
    except TypeError:
        return str(v)


def props(rna_obj, skip=("rna_type",)):
    out = {}
    for p in rna_obj.bl_rna.properties:
        if p.identifier in skip or p.type == "COLLECTION":
            continue
        try:
            out[p.identifier] = val(getattr(rna_obj, p.identifier))
        except Exception as e:
            out[p.identifier] = f"<error {e}>"
    return out


data = {"blend": bpy.data.filepath, "blender": bpy.app.version_string}

arm = bpy.data.objects.get(ARMATURE_NAME)
if not arm:
    raise RuntimeError(f"Armature '{ARMATURE_NAME}' not found")

bones = {}
for pb in arm.pose.bones:
    cons = [props(c) for c in pb.constraints]
    ik = {"ik_stretch": pb.ik_stretch, "lock_ik": [pb.lock_ik_x, pb.lock_ik_y, pb.lock_ik_z]}
    if cons or any(ik["lock_ik"]) or pb.ik_stretch:
        bones[pb.name] = {"constraints": cons, "ik": ik, "rotation_mode": pb.rotation_mode}
data["bones_with_constraints"] = bones
data["all_bone_names"] = [b.name for b in arm.pose.bones]

data["armature_drivers"] = (
    [{"data_path": d.data_path, "index": d.array_index, "expr": d.driver.expression,
      "variables": [{"name": v.name, "type": v.type,
                     "targets": [{"id": str(t.id), "data_path": t.data_path,
                                  "transform_type": t.transform_type} for t in v.targets]}
                    for v in d.driver.variables]}
     for d in arm.animation_data.drivers]
    if arm.animation_data else []
)

empties = {}
for o in bpy.data.objects:
    if o.type == "EMPTY":
        empties[o.name] = {
            "location": val(o.location), "rotation_euler": val(o.rotation_euler),
            "rotation_mode": o.rotation_mode, "parent": o.parent.name if o.parent else None,
            "hide_viewport": o.hide_viewport, "constraints": [props(c) for c in o.constraints],
        }
data["empties"] = empties

data["objects"] = [{"name": o.name, "type": o.type, "hidden": o.hide_viewport or o.hide_get(),
                    "modifiers": [{"name": m.name, "type": m.type,
                                   "object": getattr(getattr(m, "object", None), "name", None)}
                                  for m in o.modifiers]}
                   for o in bpy.data.objects if o.type != "EMPTY"]

data["shape_keys"] = {
    o.name: [{"name": k.name, "value": round(k.value, 3)} for k in o.data.shape_keys.key_blocks]
    for o in bpy.data.objects
    if o.type == "MESH" and o.data.shape_keys
}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=1, ensure_ascii=False)
print("Wrote", OUT)

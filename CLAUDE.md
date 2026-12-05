# LSL-blender — Project Context for Claude Code

This project defines and bakes Latvian Sign Language (LSL) animations for a 3D avatar. Signs are described in `signs.json`, which drives a Blender rig via Python scripts. The output is a GLB file used by the `LSL-demo` web viewer.

**GLB file size reference:** Each additional sign adds approximately **54.5 KB** (measured: +545 KB for 10 new signs, going from 143 → 153 signs, 18,224 → 18,769 KB).

---

## How the rig works

The avatar is **Laura**, a VRoid character imported into Blender via the VRM add-on. The armature is driven by **Empty objects** (plain axes). Bones follow these empties via **IK, Copy Rotation, and Damped Track constraints**.

| Component | Example item | Role for example item |
|---|---|---|
| Armature | `Armature` | VRoid Laura skeleton (`J_Bip_*` bone naming) |
| Empties | `Empty_LeftArm`, `Empty_LeftHand`, `Empty_LeftHandIndex1` | Plain 3D axes. Bone Constraints point to these, so moving them drives the full Armature |
| Arm bones | `J_Bip_R_UpperArm` | **IK** targeting `Empty_RightArm` |
| Forearm bones | `J_Bip_R_LowerArm` | **IK** targeting `Empty_RightHand` + **Copy Rotation** targeting `Empty_RightArm` |
| Hand bones | `J_Bip_R_Hand` | **Copy Rotation** targeting `Empty_RightHand` |
| Finger bones | `J_Bip_R_Index1` | **Damped Track** targeting `Empty_RightHandIndex1` |
| Head bone | `J_Bip_C_Head` | **Damped Track** targeting `Empty_Head` |
| Neck bone | `J_Bip_C_Neck` | **Copy Rotation** targeting `Empty_Head`, Mix: **Replace** |
| Chest bone | `J_Bip_C_Chest` | **Copy Rotation** targeting `Empty_Chest`, Mix: **Add** (sign-specific lean, `"chest"` in `signs.json`) |
| Shoulder bones | `J_Bip_R_Shoulder` | **IK** targeting `Empty_RightShoulder`. Static by default (keeps Armature stable); a sign can raise/lower it with `"right_shoulder"` / `"left_shoulder"` (`loc_x/y/z` in metres) |
| Eye bones | `J_Adj_L_FaceEye`, `J_Adj_R_FaceEye` | **Copy Rotation** (Add mode, local space) targeting `Empty_LeftEye` / `Empty_RightEye`. Gaze is keyframed by `animate_eyes()` (default `DEFAULT_*EYE_ROT` in `config.py`, override with `"eyes": {"rot_x/y/z"}` in `signs.json`) |

All Copy Rotation constraints on the neck, chest, forearm and hand bones use axes X/Y/Z, no invert, influence 1.0, and World space for both target and owner. The eye constraints are the exception (Add mode, local owner space). `assign_bones.py` creates all of them.

Note: VRoid uses `Little` for the pinky finger (e.g. `J_Bip_R_Little1`), which maps to the `Empty_RightHandPinky*` empties.

There are two sets of empties — one per hand side:

| Category | Right side | Left side |
|---|---|---|
| Arm position + forearm rotation | `Empty_RightArm` | `Empty_LeftArm` |
| Wrist position + rotation | `Empty_RightHand` | `Empty_LeftHand` |
| Finger joints (15 each) | `Empty_RightHandThumb1..3`, `Index1..3`, `Middle1..3`, `Ring1..3`, `Pinky1..3` | same pattern on Left |

Eye bones are driven by `Empty_LeftEye` / `Empty_RightEye` through Copy Rotation constraints (set by `assign_bones.py`). Rotation `(0, 0, 0)` on the empty is the natural forward gaze. `animate_eyes()` in `animation_moves.py` keyframes both empties for every sign. The old driver-based approach (`LOC_Y_SCALE` / `ROT_Z_SCALE`) is gone, and `assign_bones.py` removes any leftover drivers.

**Coordinate system:** World-space, Y forward, Z up. In `Location_Neutral` the hand empty is at about z = 1.46 m and the arm empty at about z = 1.3 m.

---

## Pose files (`poses/` directory)

Each pose is a JSON file capturing empty positions/rotations. Three types:

### Shape (hand finger configuration)
Filename pattern: `LSL_Hand_<Name>.json`
Contains `"fingers"` key → per-empty `location` [x,y,z] **only**. Rotation is not stored because all finger bones use **Damped Track** constraints, which fully override `rotation_euler`. Only the empty's world position matters for finger posing.

Available shapes examples: `Hand_A`, `Hand_B`, `Hand_C`, ... `Hand_R`, `Hand_Relaxed`, `Hand_T`, ... `Hand_Z`, `Hand_1`…`Hand_6`, `Start_Position`

### Location (arm/wrist world position)
Filename pattern: `LSL_Location_<Name>.json`
Contains `"arm"` key (arm empty location) and `"hand"` key (wrist empty location).

New locations are added regularly — check `poses/LSL_Location_*.json` for the full current list. Examples: `Location_Neutral` (default fingerspelling position), `Location_Chest`, `Location_Belly`, `Location_Shoulder`.

### Orientation (forearm + wrist rotation)
Filename pattern: `LSL_Orientation_<Name>.json`
Contains `"arm"` key (forearm/arm empty rotation) and/or `"hand"` key (wrist rotation). Rotation values are stored in **degrees**, rounded to the nearest 5 (e.g. `[0, 270, 180]`). Do not write raw radian values — `pose_io.py` converts automatically on save/load.

Orientation files follow the pattern `Orientation_<FingerDirection>_[xN]_[yN]_<PalmDirection>_[zN]_[ArmModifier]`:

- **FingerDirection** — determined by hand `x` + `y` rotation (hand-local axes). Canonicals: `Upwards` (x=270, y=180), `Down` (x=90, y=180), `Left` (x=180, y=180), `Forwards` (x=270,y=270 palm-down / x=90,y=90 palm-up). Deviations: `_xN` = +N×15° on x; `_yN` = +N×15° on y; `_ynN` = −N×15° on y (negative needs explicit suffix, positive does not).
- **PalmDirection** — determined by hand `z` rotation (world/body-relative). Canonicals: `Forwards` (z=−90, toward camera), `Left` (z=0), `Back` (z=90), `Right` (z=180). Deviations: `_zN` = +N×15° from canonical z. Exception: `Up` and `Down` are palm descriptors that describe wrist roll (encoded via x,y, not z) — they are not z-axis canonicals. All other palm canonicals are z-axis based.
- **ArmModifier** — optional: `_High` (arm elevated, near face) or `_Low` (arm lowered, near belly).

Special case — Down/Up wrist-roll canonicals: `Forwards_Down`, `Left_Down`, `Right_Down`, `Forwards_Up` are compound canonicals where the first word is the world-space direction and `Down`/`Up` is the wrist roll. **All Down canonicals have y=270, z=0 — only x varies.** The word before `Down` encodes world-space direction via x (hand-local). z is degenerate (gimbal lock) at y=270, so z=0 is always used. Never use z=−90 for Down orientations — the old `Forwards_Down` value of (270,270,−90) was a gimbal-lock artifact; correct value is (180,270,0). Deviations use the same _xN/_yN/_zN notation from the canonical's x,y,z. Example: x=210, y=270, z=0 → nearest is `Left_Down` (x=270,y=270,z=0); x=210<270 → redirect x to Left(180): 2 steps → `Left_x2_Down`.

Note: `z` (palm direction) is world/body-relative and matches model POV. `x`/`y` (finger direction) are hand-local — a name like `Upwards` describes the hand's local rotation axis, which may not match world-up depending on arm position.

**Canonical reference table:**

| Canonical | Role | x | y | z |
|---|---|---|---|---|
| `Upwards` | Finger | 270 | 180 | — |
| `Down` | Finger | 90 | 180 | — |
| `Left` | Finger | 180 | 180 | — |
| `Right_Down` | Down wrist-roll canonical | 90 | 270 | 0 |
| `Forwards_Down` | Down wrist-roll canonical | 180 | 270 | 0 |
| `Left_Down` | Down wrist-roll canonical | 270 | 270 | 0 |
| `Forwards_Up` | Up wrist-roll canonical | 90 | 90 | −90 |
| `Forwards` | Palm (z-axis) | — | — | −90 |
| `Left` | Palm (z-axis) | — | — | 0 |
| `Back` | Palm (z-axis) | — | — | 90 |
| `Right` | Palm (z-axis) | — | — | 180 |

One step = 15°. To find steps: `(value − canonical) / 15`.

Always use the **nearest canonical** as the step base. If a value falls between two canonicals, pick whichever is closer and express the deviation as positive steps from it. **x and z never use negative steps** — this is a hard rule even if it means more steps from a previous canonical. For x: if the value is below a canonical, step positively from the previous canonical instead (e.g. x=255 is 1 step below Upwards, but must be written as `Left_x5`, not `Upwards_xn1`). For z: same — if the value is below a z canonical, step positively from the previous z canonical. Only y uses explicit negative suffix (`_ynN`).

**How to derive a name from raw x, y, z values:**
1. **Finger canonical**: compute step distance from each finger canonical `(|x−cx| + |y−cy|) / 15`. Pick nearest. If x < canonical x, redirect to previous canonical (no negative x).
2. **x deviation**: `(x − canonical_x) / 15` → `_xN` (always positive).
3. **y deviation**: `(y − canonical_y) / 15` → `_yN` if positive, `_ynN` if negative.
4. **Palm canonical**: find nearest z canonical. If z < canonical z, redirect to previous z canonical (no negative z). Deviation: `(z − canonical_z) / 15` → `_zN`.
5. Assemble: `<FingerCanonical>_[xN]_[yN]_<PalmCanonical>_[zN]_[ArmModifier]`

**Example — x=270, y=300, z=−60:**
- Finger: nearest is `Forwards_Down` (x=270,y=270), 2 y-steps away. Split into `Forwards` + `Down`. y=300−270=30=+2 → `_y2`. x exact.
- Palm: `Down` uses z=−90 baseline. z=−60: −60−(−90)=30=+2 → `_z2`.
- Result: `Forwards_y2_Down_z2`.

**Example — x=240, y=150, z=−90:**
- Finger: nearest is Upwards (270,180) at 2+2=4 steps, but x=240<270 → redirect to Left (180,180). From Left: x=240−180=60=+4 → `_x4`; y=150−180=−30=−2 → `_yn2`.
- Palm: z=−90 = Forwards exactly, no deviation.
- Result: `Left_x4_yn2_Forwards`.

New orientations are added regularly — check `poses/LSL_Orientation_*.json` for the full current list. Visual key sheet (with images): https://docs.google.com/spreadsheets/d/1BP68zZNWOghkV6bqSZB2Gtae7Y1n_62l6U1eOSaALEI/edit?usp=sharing

To add a new pose, position the empties in Blender, then export the JSON via `pose_io.py`. The naming convention is `LSL_<Type>_<Name>.json`.

> **Coordinate convention — all pose files store right-hand data.** When a pose is loaded for the left side, `load_pose` mirrors it automatically (negates x of location; negates y, z of rotation Euler). To save a pose captured on the left-hand empties in right-hand space, use `save_pose(..., side="left")` — it un-mirrors before writing so the resulting file is compatible with the standard load path.

---

## Sign definitions (`signs.json`)

Each entry in `signs.json` defines one sign clip. The key is the word/letter that will become the animation clip name in the GLB.

```json
"word": {
    "right": {
        "shape":       "Hand_X",           // finger shape pose name (without LSL_ prefix)
        "location":    "Location_Neutral", // arm/wrist position pose name
        "orientation": "Orientation_X",    // forearm/wrist rotation pose name
        "move":        null                // movement — see below
    },
    "left": {
        "shape": "Start_Position",         // "Start_Position" = left hand stays at rest (inactive)
        "orientation": "Start_Position",
        "move": null
    },
    "head": null,                          // null, "Head_Nod", "Head_Yes" (affirmative lift+nod), or "Head_No" (side shake)
    "chest": null,                         // null, or dict with rot_x/rot_y/rot_z (degrees) — e.g. {"rot_x": 10} for lean forward
    "expression": "neutral",               // facial expression (e.g., happy, sad, smiling etc.)
    "duration": 10                         // frames the sign is held (10 = ~0.4 s at 24 fps)
}
```

**Head pose** — `"head"` accepts a dict with optional `rot_x/y/z` (degrees) and `loc_x/y/z` (metres) for a static pose held during the sign. Optional `move_rot_x/y/z` and `move_loc_x/y/z` apply an additional delta from `start_hold` → `end_hold`, mirroring the chest `move_rot_*` pattern. E.g. `{"rot_x": 95, "rot_z": 10, "move_rot_z": -5}` tilts right then rotates back during the hold.

**Other optional keys** — `"eyes"`: `{"rot_x/y/z": degrees}` gaze override (default gaze from `config.py`). `"right_shoulder"` / `"left_shoulder"`: `{"loc_x/y/z": metres}` shoulder raise/lower, relative to rest, returning at the end of the sign.

**Left hand inactive** (right-hand-only sign): set `left.shape = "Start_Position"` and `left.orientation = "Start_Position"`. Do NOT include a `location` key.

**Left hand mirrors right hand** (symmetric sign): set `"left": "mirror_right"`. The bake pipeline reflects the right hand pose across the body midplane automatically.

**Two-handed independent sign** (different moves per hand): provide full `shape`, `location`, `orientation`, `move` for both `right` and `left`.

**Rotation offsets** — add `"arm_rot_offset": [x, y, z]` or `"hand_rot_offset": [x, y, z]` (degrees) inside a `right`/`left` dict to nudge the arm or wrist empty's rotation on top of the orientation pose. Mirrored automatically for the left hand (y and z negated). Use when the nearest existing orientation pose is close but not exact and creating a new pose file would be overkill. Location offsets are intentionally not supported — nudging the IK target location interacts badly with movements and the lock step; use a new `Location_*` pose file instead.

### Movement types (`move` field)

`move` can be `null`, a string shorthand, or a dict with `"type"`:

**Generic param available on all dict move types:** `"from_shape"` — overrides the finger shape keyframed at the move's start frame (the sign's `"shape"` field remains the end shape). Handled by the dispatcher before calling the move function, so it works with `flip`, `wave`, `slide`, etc.

**Generic param available on all dict move types:** `"use_relaxed": true` — inserts a `Hand_Relaxed` keyframe at the move midpoint for smoother hand shape transitions (avoids finger twisting when combined with `from_shape`). Filters to Index/Middle/Ring/Pinky — thumb is not affected.

**Generic param available on all dict move types (when `end_shape` is also set):** `"shape_transition": [start_frac, end_frac]` — pins the starting shape at `start_frac` of duration and `end_shape` at `end_frac`, letting the transition happen at a specific point within a repeated move (e.g. across the boundary between two orbit cycles). Both values are fractions of `duration` (0.0–1.0). When used, omit `use_relaxed` to avoid conflicting midpoint keyframes.

#### Quick reference — which type to pick

| Type | Rotation | Location delta | Oscillates | Bezier/ease | Best for |
|---|---|---|---|---|---|
| `flip` | rot_x/y/z | loc_x/y/z | No — ends at target | `settle` param | One-way wrist rotate and/or translate; most word moves |
| `wave` | rot_x/y/z | loc_x/y/z | Yes — `cycles` sweeps | No | Repeated side-to-side oscillation; denial gestures |
| `slide` | No | direction (left/right/up/down) + distance | `moves > 1` only | No | Wrist translation; repeated nudge |
| `checkmark` | two-stroke (rot1/rot2) | No | No — two-stroke path | No | Diacritic consonants (č, ģ, ķ, ļ, ņ, š, ž) |
| `halfcircle` | No | arc path | No | No | Half-circle wrist arc, inner or outer direction |
| `s_shape` | No | S-curve path | No | No | S-curve wrist path |
| `finger_wiggle` | rot_x/y/z | loc_x/y/z | Yes — `cycles` | No | Oscillating finger shape change; optional simultaneous hand rotation/translation |
| `circle` | two-axis circular rotation | No | `cycles` full rotations | `settle` (last cycle only) | Circular wrist rotation on two axes; oval possible via radius_a/radius_b |
| `orbit` | optional rot_x/y/z | circular/oval location path | `cycles` full loops | `settle` (last cycle only) | Hand traces a circle or oval in space (frontal/horizontal/sagittal plane) |
| `scallop` | No | diagonal drift + upward arches | `cycles` scallops | `settle` param | Repeated upward-arching scallops (◠◠◠) drifting diagonally; use for "paldies" and similar |

#### Full parameter reference

| Value | Effect | Typical duration |
|---|---|---|
| `null` | Static hold | 10 |
| `{ "type": "checkmark", "rot1_x": 0, "rot1_y": 30, "rot1_z": -30, "rot2_x": 0, "rot2_y": 0, "rot2_z": -75 }` | Wrist traces a `\/` path: starts at base orientation, rotates to `rot1` (the `\` stroke), then to `rot2` (the `/` stroke). All six rot params are optional — defaults shown. Used for diacritic consonants (č, ģ, ķ, etc.) | 18 |
| `"halfcircle"` | Wrist traces a half-circle arc | 20 |
| `"s_shape"` | Wrist traces an S curve | 20 |
| `{ "type": "wave", "rot_x": 20, "loc_x": 0.02, "loc_y": 0, "loc_z": 0, "cycles": 2 }` | Wrist oscillates (rotation + location) for `cycles` full back-and-forth sweeps. `loc_x` negated for left hand; `loc_y`/`loc_z` are symmetric. All params optional — defaults shown. Used for denial/no gestures | 16 |
| `{ "type": "flip", "rot_x": 0, "rot_y": 0, "rot_z": 0, "loc_x": 0, "loc_y": 0, "loc_z": 0, "arm_rot_x": 0, "arm_rot_y": 0, "arm_rot_z": 0, "from_shape": null, "use_relaxed": false, "settle": true, "use_quaternion": false, "rot_end_pct": null, "loc_end_pct": null }` | Wrist rotates and/or translates by the given delta (mirrored for left hand automatically). `arm_rot_x/y/z`: optional rotation delta applied to the arm empty — mirrored automatically. `from_shape`: overrides finger shape at start (sign's `"shape"` is the end shape). `use_relaxed: true`: inserts Hand_Relaxed at midpoint for smooth shape transitions. `use_quaternion: true`: quaternion SLERP — required near gimbal lock (hand Y ≈ ±90°/270°). `settle: false`: clean 2-keyframe linear move. `rot_end_pct`: fraction of duration at which rotation finishes (e.g. `0.5` = halfway); location continues independently. `loc_end_pct`: fraction at which location finishes; rotation continues independently. Both default to standard 70%/100% settle timing when omitted. Examples: `{"type": "flip", "rot_y": -90, "settle": false}` (upstroke after `halfcircle`); `{"type": "flip", "rot_y": 160, "use_quaternion": true}`; `{"type": "flip", "rot_y": 70, "loc_x": -0.03, "rot_end_pct": 0.5, "settle": true}` | 12–14 |
| `{ "type": "slide", "direction": "right", "distance": 0.15, "moves": 1 }` | Wrist slide. `moves=1` (default): single one-way translation. `moves>1`: oscillating nudge — wiggles in direction and back, repeated `moves` times. All params optional except `direction`. | 12–14 |
| `{ "type": "finger_wiggle", "shape_2": "Hand_Relaxed", "cycles": 3, "use_relaxed": true, "end_shape": null, "rot_x": 0, "rot_y": 0, "rot_z": 0, "loc_x": 0, "loc_y": 0, "loc_z": 0 }` | Alternates between the sign's base shape and `shape_2` for `cycles` oscillations. `cycles` accepts `.5` increments — e.g. `1.5` ends on `shape_2`. `use_relaxed: false`: direct transition, no twist-prevention. `end_shape`: overrides shape locked at settle frame. `rot_x/y/z`: optional total rotation delta applied linearly over the duration. `loc_x/y/z`: optional location delta; `loc_x` negated for left hand. | — |
| `{ "type": "orbit", "plane": "xz", "radius_a": 0.05, "radius_b": null, "cycles": 1, "direction": "cw", "settle": false, "rot_x": 0, "rot_y": 0, "rot_z": 0, "drift_loc_x": 0, "drift_loc_y": 0, "drift_loc_z": 0 }` | Hand empty moves in a circular/oval **location** path. `plane`: `"xz"` (frontal, default), `"xy"` (horizontal), `"yz"` (sagittal). `radius_a`/`radius_b`: metres along each axis (omit `radius_b` for circle). `direction`: `"cw"`/`"ccw"` viewed into the plane; mirrored for left hand on X-containing planes. `settle: true`: eases back to sign position after last loop. `rot_x/y/z`: total rotation delta applied linearly — skips orientation-lock step when set. `drift_loc_x/y/z`: total location drift (metres) accumulated linearly over the full duration, added on top of the circular path at each keyframe; `drift_loc_x` negated for left hand. Example: `{"type": "orbit", "plane": "xz", "radius_a": 0.05, "cycles": 1, "direction": "cw"}` | 20–28 |
| `{ "type": "scallop", "loc_x": 0, "loc_y": 0, "loc_z": 0, "arch_height": 0.04, "cycles": 3, "settle": false, "rot_x": 0, "rot_y": 0, "rot_z": 0, "drift_rot_x": 0, "drift_rot_y": 0, "drift_rot_z": 0 }` | Hand traces N upward-arching scallop curves (◠◠◠) while drifting diagonally. `loc_x/y/z` = total displacement (loc_x negated for left hand). `arch_height` = metres above travel line at each peak. `settle: true` eases the final position in smoothly. `rot_x/y/z` (degrees): wrist rotation delta applied at each arch peak, returning to origin at each end-point. `drift_rot_x/y/z` (degrees): rotation accumulated evenly over the full duration, independent of cycles — at each keyframe the drift offset is proportional to that frame's time position (0 → full delta). Both are additive and mirrored for the left hand (y and z negated). Example: `{"type": "scallop", "loc_x": -0.08, "arch_height": 0.04, "cycles": 3, "drift_rot_z": -60}` | 24–36 |
| `{ "type": "circle", "plane": "xz", "radius_a": 20, "radius_b": null, "cycles": 2, "direction": "cw", "settle": false }` | Wrist rotates in a circular pattern across two rotation axes. `plane`: axis pair — `"xz"` (default), `"xy"`, `"yz"`. `radius_a`/`radius_b`: amplitude in degrees on each axis (omit `radius_b` for circle). `direction`: `"cw"`/`"ccw"`; mirrored for left hand. `settle: true`: eases into final position after the last cycle only. | 20–28 |

Long-vowel letters (ā, ē, ī, etc.) typically reuse the base letter's shape + a `slide` move. Diacritic consonants (č, ģ, ķ, ļ, ņ, š, ž) typically reuse the base consonant's shape + a `checkmark` move.

---

## Adding a new animation move

1. Write `animate_xyz(start_frame, duration, side, ...)` in `scripts/animation_moves.py`.
2. Add one entry to `MOVE_REGISTRY` in the same file:
   ```python
   "my_move": (animate_xyz, sets_protect_rotation),
   ```
   - `sets_protect_rotation` — `True` if the move drives wrist rotation (prevents the lock step from overwriting it with the orientation pose).
   - The lock step always freezes the wrist's *current* location (`use_location=False`) — no per-move flag needed. If you ever need to re-apply the pose-file location instead (e.g. a "snap-back" move), restore a `sets_is_movement` bool as the second tuple element and wire it back through `dispatch_move_or_list` → `lock_pose_at_frame(use_location=not is_movement)`.
3. If the move accepts extra parameters beyond `start_frame, duration, side`, add a kwarg-extraction branch for it inside `dispatch_move` in the same file.

`sequence.py` and `bake.py` both call `dispatch_move_or_list` — **no changes needed there**.

---

## Adding a new sign — checklist

1. **If a new hand shape is needed:** position finger empties in Blender, export via `pose_io.py`, save as `poses/LSL_Hand_<Name>.json`.
2. **If a new location is needed:** position arm/wrist empties, export, save as `poses/LSL_Location_<Name>.json`.
3. **If a new orientation is needed:** rotate forearm/wrist empties, export, save as `poses/LSL_Orientation_<Name>.json`.
4. **Add the sign entry to `signs.json`** using existing pose names.
5. **Bake:** run `bake_all_signs_to_glb()` (or `bake_single_sign("word")`) in Blender from `main_blender_script.py`.
6. **Copy** the output `lsl_3d_model.glb` to `LSL-demo/3d_model/lsl_3d_model.glb`.
7. **Restart** the Gradio app and test.

---

## Key scripts

Native `main_blender_script.py` – lives in Blender:
```
import bpy

def _run(name):
    path = bpy.path.abspath(f"//scripts/{name}")
    with open(path, 'r') as f:
        exec(compile(f.read(), path, 'exec'), globals())

_run("config.py")
_run("pose_io.py")
_run("animation_moves.py")
_run("sequence.py")
_run("bake.py")
_run("setup.py")

load_library_from_file("signs.json")
setup_arm_pole_targets()  # angles/positions defined in config.py (POLE_R_ANGLE=150, POLE_L_ANGLE=45)

# ── COMMANDS ──────────────────────────────────────────────────────────────────

# 1. SAVE
#save_hand_pose("Relaxed")                      # saves to poses/LSL_Hand_Relaxed.json (finger locations only)
#save_location_pose("Neutral")                  # saves to poses/LSL_Location_Neutral.json
#save_orientation_pose("Upwards")               # saves to poses/LSL_Orientation_Upwards.json (degrees, rounded to 5)

# 2. LOAD (for viewport preview)
#load_pose("Hand_5")
#load_pose("Location_Neutral")
#load_pose("Orientation_BackwardsNumbers")
#load_pose("Hand_W", apply_fingers=True, filter_fingers=["Thumb"])
#load_pose("Start_Position")

# 3. RUN SEQUENCE PREVIEW
#create_sequence("10 k a")
#reset_animation()

# 4. BAKE
#bake_all_signs_to_glb()                       # main function for baking
#bake_all_signs_to_glb(signs_filter=["kā", "mans"])
```

| File | Purpose |
|---|---|
| `signs.json` | Sign library — the main data file to edit when adding signs |
| `scripts/config.py` | Empty object names, armature name, paths |
| `scripts/pose_io.py` | `load_pose(name, side, ...)` — applies a pose JSON to empties; also exports poses |
| `scripts/animation_moves.py` | Movement animation functions (`animate_slide`, `animate_checkmark`, etc.) |
| `scripts/sequence.py` | `create_sequence(sentence)` — Blender viewport preview (does NOT affect GLB) |
| `scripts/bake.py` | `bake_all_signs_to_glb()` — bakes all NLA clips and exports the GLB |
| `scripts/setup.py` | `setup_arm_pole_targets()` — one-time rig setup; adds IK pole targets to prevent elbow flip |
| `scripts/utils_json_edit.py` | Batch-edit `signs.json` fields (e.g. duration) from the command line |
| `scripts/dump_rig.py` | **Read-only diagnostic.** Run it from Blender's Scripting tab (Text → Open → Run Script) to write `rig_dump.json` next to the `.blend`: every bone constraint with all settings, armature drivers, empties (location/rotation/parent), mesh objects with modifiers and visibility, and shape keys. Use it to check what the `.blend` really contains before trusting this document. Output is git-ignored |

### One-time rig setup — IK pole targets

Call **once per Blender session** after scripts are loaded (also called automatically by `bake_all_signs_to_glb()`):

```python
setup_arm_pole_targets()
```

Pole target positions and angles are defined in `config.py` (`POLE_R_LOC`, `POLE_L_LOC`, `POLE_R_ANGLE`, `POLE_L_ANGLE`). Currently positions `(0.55, 0.4, 0.8)` / `(-0.55, 0.4, 0.8)` and angles `150°` / `40°`. If elbow direction looks off, tune the angles in `config.py` in steps of 15–30°.

**When testing orientations manually**, always pass `apply_arm_location=False` for orientation-only poses, otherwise the hand empty gets moved to an unexpected position:
```python
load_pose("Location_Neutral", side="right")
load_pose("Orientation_Backwards", side="right", apply_arm_location=False, apply_arm_rotation=True, apply_fingers=False)
```

`pose_io.py` key function:
```python
load_pose(pose_name, side="right",
          apply_arm=True, apply_fingers=True,
          apply_arm_location=True, apply_arm_rotation=True,
          keyframe_on_frame=None)
```
`pose_name` is the filename stem minus `LSL_` prefix and `.json` suffix, e.g. `"Hand_A"`, `"Location_Neutral"`, `"Orientation_Upwards"`, `"Start_Position"`.

---

## Facial expressions

Signs can include an `"expression"` field in `signs.json`. The value is one of the short names below, which map to VRoid shape key names (defined in `config.py` as `EXPRESSION_MAP`).

| `signs.json` value | VRoid shape key | VRoid Studio name | Description |
|---|---|---|---|
| `"neutral"` | `Fcl_MTH_Close` 0.5, `Fcl_MTH_Fun` 0.3 | — | Default expression shown during signs; composite, does NOT use `Fcl_ALL_Neutral` |
| `"smiling"` | `Fcl_ALL_Fun` | Smiling | Gentle smile expression |
| `"happy"` | `Fcl_ALL_Joy` | Happy | Joyful / laugh expression |
| `"angry"` | `Fcl_ALL_Angry` | Angry | Angry expression |
| `"sad"` | `Fcl_ALL_Sorrow` | Sad | Sad / sorrowful expression |
| `"surprised"` | `Fcl_ALL_Surprised` | Surprised | Surprised / shocked expression |
| `"questioning"` | `Fcl_BRW_Surprised` 1, `Fcl_EYE_Spread` 0.3, `Fcl_MTH_Surprised` 0.3, `Fcl_MTH_Close` 1.5 | — | Raised brows (questioning look); composite |
| `"concerned"` | `Fcl_BRW_Sorrow` 0.8, `Fcl_MTH_U` 0.6, `Fcl_EYE_Angry` 0.5 | — | Worried / concerned look; composite |
| `"squint"` | `Fcl_BRW_Sorrow` 0.5, `Fcl_EYE_Angry` 0.7 | — | Squinting eyes; composite |
| `"mth_m"`, `"mth_f"` | `Fcl_MTH_Close` 8, `Fcl_MTH_Angry` 1.0 | — | Mouth shapes for the letters m and f |
| `"mth_a"`, `"mth_e"`, `"mth_i"`, `"mth_o"`, `"mth_u"` | `Fcl_MTH_A/E/I/O/U` | — | Mouthing visemes for vowels |
| `"mth_b"`, `"mth_c"`, `"mth_d"`, `"mth_g"`, `"mth_h"`, `"mth_j"`, `"mth_k"`, `"mth_l"`, `"mth_n"`, `"mth_p"`, `"mth_r"`, `"mth_s"`, `"mth_t"` | combinations of `Fcl_MTH_A/I/Close` at partial weights | — | Mouthing visemes for consonants. The viewer picks them per letter through `VISEME_MAP` in `viewer.html` (other letters reuse these, e.g. v → `mth_f`, ž → `mth_s`) |

The viewer also has an `"eyes_closed"` entry (`Fcl_EYE_Close_L` + `Fcl_EYE_Close_R`) that exists only in `viewer.html`, not in `config.py`. See `EXPRESSION_MAP` in `config.py` for the exact current weights.

VRoid also exports per-component shape keys (browsable via `face.data.shape_keys.key_blocks`):
- `Fcl_BRW_*` — eyebrow shapes
- `Fcl_EYE_*` — eye shapes (including `Fcl_EYE_Close`, `Fcl_EYE_Close_R`, `Fcl_EYE_Close_L`)
- `Fcl_MTH_*` — mouth shapes (including vowel shapes `Fcl_MTH_A/I/U/E/O`)

The `EXPRESSION_MAP` in `config.py` supports two value forms:
- **String** — a single shape key name, applied at weight `1.0`
- **Dict** — `{"ShapeKeyName": weight, ...}` for composite expressions (e.g. `{"Fcl_BRW_Sorrow": 0.8, "Fcl_MTH_U": 0.6}`). All current entries use this form

To add a new expression, add an entry to `EXPRESSION_MAP` and use the name in `signs.json`. `keyframe_expression` in `pose_io.py` handles both forms automatically.

> **Keep in sync with the Gradio viewer:** `EXPRESSION_MAP` in `config.py` must be mirrored in `EXPRESSION_MORPHS` in `LSL-demo/frontend/viewer.html`. The viewer ignores all baked expression data and drives morphs entirely from its own JS table — so any new or changed expression entry in `config.py` must be added to `EXPRESSION_MORPHS` as well (same key name, same shape-key → weight pairs). `"eyes_closed"` is a viewer-only entry and does not need a match in `config.py`. All other entries, including `neutral` (`Fcl_MTH_Close` 0.5, `Fcl_MTH_Fun` 0.3), are identical in both files.

> **Note:** Signs with `"expression": "neutral"` show the defined neutral composite above. `keyframe_expression(None, frame)` sets every expression shape key to 0, and the bake uses that all-zero state on the first and last frame of each clip (the transition frames), so those differ slightly from `neutral`.

### VRoid morph target / multi-mesh behaviour

VRoid exports **multiple meshes that share the same morph target name**. Any code that drives morphs must iterate **all** meshes (not just the first found), otherwise only part of the expression changes (e.g. lashes close, eyelid skin stays open).

In Three.js (viewer side):
```javascript
// Collect ALL meshes that carry a given morph key
var targets = [];
gltf.scene.traverse(function(node) {
  if ((node.isMesh || node.isSkinnedMesh) && node.morphTargetDictionary
      && 'Fcl_EYE_Close' in node.morphTargetDictionary) {
    targets.push({ mesh: node, idx: node.morphTargetDictionary['Fcl_EYE_Close'] });
  }
});
```

**Iris depth issue:** VRoid's iris protrudes slightly in front of the face skin. When the eyelid morph closes, the iris can show through. Fix: apply a negative polygon offset to eyelid meshes (`polygonOffsetFactor = -1, polygonOffsetUnits = -4`).

### VRoid mesh inventory

| Mesh | Contains morphs? | Notes |
|---|---|---|
| `Face` | Yes — 57 `Fcl_*` shape keys (plus `Basis`) | The only mesh with shape keys in the current `.blend` (checked with `scripts/dump_rig.py`) |
| `Body` | No | Body skin |
| `Hair` | No | Hair mesh |
| `Torso` | No | Extra body mesh present in the current `.blend` |
| `Shirt_Default` | No | Visible by default (turtleneck) |
| `Shirt_CropTop`, `Gloves` | No | Hidden in Blender; shown by the viewer at runtime |

All meshes have an Armature modifier pointing to `Armature`.

> **Neutral expression:** VRoid has no brow or eye "Neutral" shape key (their neutral state is all zeros), so `neutral` only sets the mouth keys. `Fcl_BRW_Neutral` / `Fcl_EYE_Neutral` were removed from `config.py` and `viewer.html` because they did not exist on `Face` and were silently ignored.

Mesh names above are the defaults after a single VRM import. Multiple imports append `.001`, `.002` suffixes — check the Outliner after re-import.

### Bones relevant to animation (beyond arm/hand)

| Bone | Used for |
|---|---|
| `J_Bip_C_Chest` | Breathing animation (subtle X-axis rotation); also driven by `Empty_Chest` via Copy Rotation for sign-specific lean movements |
| `J_Bip_L_Shoulder` | Breathing animation (subtle shoulder rise) |
| `J_Bip_R_Shoulder` | Breathing animation (subtle shoulder rise) |
| `J_Bip_C_Head` | Head driven by `Empty_Head` (Damped Track) |

---

## Bake pipeline (brief)

`bake_all_signs_to_glb()` in `bake.py`:
1. Clears stale NLA tracks and old actions from previous bakes (prevents `.001` suffix conflicts).
2. For each sign: calls `_animate_sign_for_baking()` to set keyframes on empties, then `_bake_armature()` to evaluate the IK-resolved bone matrices at every frame and write them to a new action.
3. Pushes each baked action to an NLA track named after the sign word.
4. Temporarily removes bone constraints, exports the GLB (`export_nla_strips=True`), restores constraints.

### Known animation issues and their fixes

#### Gimbal lock — `flip` move rotates wildly on all axes
**Symptom:** Any `rot_x/y/z` value causes wild multi-axis spins when hand Y ≈ 270° (palm pointing straight forward).

**Cause:** At Y = ±90°/270° in XYZ Euler order, all three axes become collinear. Even a correct rotation produces an end Euler triplet numerically far from the start, so Blender's interpolation spins through the gap.

**Fix:** Use `"use_quaternion": true` on the `flip` move. `animate_flip` generates 8 small SLERP steps, each using the previous frame's Euler as reference, keeping values numerically close.

---

### Known bake bugs and their fixes

#### Elbow flipping in the baked GLB
**Symptom:** Elbow rotates to the wrong side in the baked GLB (flips inward or outward) even though the viewport looks correct before baking.

**Root cause:** VRoid's dual-IK chain has multiple valid solutions. When `_bake_armature` re-evaluates the armature from rest pose, the IK solver may converge to the wrong one.

**Fix (in `_bake_armature`):** Snapshot bone rotation channels before `visual_transform_apply()` (`_pre_vta_bone_quats`). Just before the bake loop: remove IK and COPY_ROTATION constraints → write `_pre_vta_bone_quats` back to those bones → restore constraints. This seeds the IK solver at the correct solution. Only IK/COPY_ROTATION bones are seeded; finger bones must be left untouched.

#### Finger bone elongation in the baked GLB
**Symptom:** Finger bones appear elongated/stretched in the viewer for sign clips. `Start_Position` looks correct; each sign-specific pose has differently distorted fingers. `create_sequence()` is unaffected.

**Root cause:** `visual_transform_apply()` writes back floating-point scale slightly != (1,1,1) due to matrix rounding. `DAMPED_TRACK` never corrects scale, so the error flows into the baked action. Secondary cause: IK seeding must be restricted to IK/COPY_ROTATION bones only — writing pre-VTA quats to finger bones changes DAMPED_TRACK's starting orientation, causing twisted/elongated appearance.

**Fix:**
1. In `_bake_armature`, after `mb.decompose()`, force `sc = (1.0, 1.0, 1.0)`.
2. Restrict IK seed writes to `_ik_seeded_bones` only. Never write pre-VTA quats to finger bones.
3. In post-bake cleanup, also set `pbone.scale = (1.0, 1.0, 1.0)` for all bones.

#### Elbow snap at sign sequence start/end (viewer only)
**Symptom:** Elbows snap slightly outward when a sign sequence starts, then snap back when the last sign's ARM_RET plays. Does not occur in `create_sequence()`.

**Root cause:** The viewer's idle breathing animation used T-pose quaternions as its base, but baked clips use Start_Position values for `J_Bip_C_Chest`/`J_Bip_L/R_Shoulder`. Since those bones are parents of the arm chain, the difference shifts elbow world position. Additionally, `startIdle()` fired mid-ARM_RET, clobbering chest/shoulder during the transition.

**Fix (in `LSL-demo/frontend/viewer.html`):**
1. In `startIdle()`, capture chest/shoulder quaternions at idle-start time (post-mixer = Start_Position) instead of at load time.
2. In `scheduleNext()`, delay `startIdle()` by `ARM_RET_FRAMES / CLIP_FPS / speed` so ARM_RET finishes first.

Each baked clip has this frame structure (at 24 fps):
- Frame 1: `Start_Position` (neutral)
- Frame 5 (mid_trans): `Hand_Relaxed` finger waypoint (active hands only)
- Frame 9 (sign_frame): full sign pose
- Frame 9–19+: movement held
- Frame +3 settle: pose locked
- Frame mid_ret: `Hand_Relaxed` finger waypoint (active hands only)
- Last frame: `Start_Position` (return to neutral)

`ARM_TRANS_FRAMES = 8`, `ARM_RET_FRAMES = 6`, `CLIP_FPS = 24` — these constants must match the values in `LSL-demo/frontend/viewer.html`.

---

## Laura (VRoid) — skin setup and re-import procedure

### Setup scripts (keep these in the .blend file)

| Script | Purpose | When to run |
|---|---|---|
| `assign_bones.py` | Sets all bone constraints (IK, Damped Track, Copy Rotation) linking `J_Bip_*` bones to `Empty_*` objects; also adds rotation drivers to the eye bones | After every VRM re-import |
| `skin_darken.py` | Bakes a darkened+warmed copy of the base skin textures (VRoid's MToon shader is lost on GLB export, leaving skin too pale in Three.js) | After every VRM re-import |

### VRoid skin texture naming

After a **clean** import (one VRM imported once), the relevant images are named:
- `_10` — body skin base colour ✓ use this
- `_11` — body **normal map** ✗ do not blend with this
- `_04` — face skin base colour ✓ use this
- `_05` — face **normal map** ✗ do not blend with this

If Blender already had images with those names from a previous import, it appends `.001`, `.002`, etc. The current `skin_darken.py` uses `_10.002` / `_04.002` because Laura was imported three times during initial setup. **After a clean re-import, update those names to `_10` and `_04`** (no suffix).

### Re-import procedure (when updating Laura in VRoid Studio)

1. **Export** updated Laura from VRoid Studio as `.vrm`.
2. **In Blender**, select the Laura meshes (Body, Face, Hair, Torso and the shirt/glove meshes) and the Armature → Delete. Then: Outliner → filter Orphan Data → purge, to remove old materials and images.
3. **Import new VRM** — File → Import → VRM, select the new file.
4. **Rename the armature** to `Armature` (must match `ARMATURE_NAME` in `config.py`).
5. **Run `assign_bones.py`** in the Scripting tab. Recreates all bone constraints.
6. **Re-run setup line** from `main_blender_script.py`: `setup_arm_pole_targets()` — re-adds IK pole targets using angles/positions from `config.py`. (If elbows flip, tune `POLE_R_ANGLE`/`POLE_L_ANGLE` in `config.py` in 15° steps.)

> **Known re-import issue — arm rotation offset:** Even when re-importing the exact same VRM, the forearm bone rest matrices can differ between imports (root cause unknown). Symptom: `Start_Position` elbows point outward/forward; moving pole targets barely helps. Fix: `ARM_ROT_Z_CORRECTION` in `config.py` applies a Z-rotation offset to the arm empty on every load. Currently set to `-120` (degrees). If a new import looks wrong, manually adjust `Empty_RightArm` Z rotation until Start_Position looks correct, then set `ARM_ROT_Z_CORRECTION = (correct_value − 270)`. The correction is applied before left-hand mirroring in `load_pose` and undone symmetrically in `save_orientation_pose`/`save_pose`, so all existing pose files stay valid.

7. **Update `skin_darken.py`** — change `'_10.002'` → `'_10'` and `'_04.002'` → `'_04'` (no suffix after a clean single import).
8. **Run `skin_darken.py`** to bake darkened skin textures. Check Material Preview — skin should look warm peach, not white.
9. **Separate clothing meshes** — see "Multiple clothing items" section below.
10. **Re-bake** — run `bake_all_signs_to_glb()`.
11. **Copy** `lsl_3d_model.glb` to `LSL-demo/3d_model/lsl_3d_model.glb`.

---

### Multiple clothing items (outfit toggle support)

VRoid Studio exports one outfit per VRM. The workflow is to export a separate VRM for each outfit and merge the unique clothing meshes into the main scene manually.

**Current setup:**
- `LauraA.vrm` — default turtleneck shirt, no gloves (base model)
- `LauraB.vrm` — crop-top shirt + gloves

**Steps (after step 8 of the re-import procedure, before baking):**

1. **Import `LauraA.vrm`** following re-import steps 1–8. This is the main model.
2. **Separate the default shirt** from the body mesh: Edit Mode → click shirt face → **L** to select linked → **P** → Separate → Selection. Rename to `Shirt_Default`.
3. **Import `LauraB.vrm`** — Blender creates `Armature.001` and `Body.001`.
4. **Redirect `Body.001`'s armature modifier** from `Armature.001` → `Armature`.
5. **Separate clothing from `Body.001`**: Edit Mode → click crop-top face → **L** → **P** → Separate. Repeat for gloves. Rename to `Shirt_CropTop` and `Gloves`.
6. **Verify armature modifiers** on `Shirt_CropTop` and `Gloves` point to `Armature`.
7. **Delete `Body.001`** and **`Armature.001`**, then **Purge orphan data** (File → Clean Up → Purge All).
8. **Hide** `Shirt_CropTop` and `Gloves` in the Outliner — viewer controls visibility at runtime; they are still exported in the GLB.

**Viewer mesh names** (must match exactly for the clothing toggle in `viewer.html` to work):

| Blender object name | Viewer constant | Shown when |
|---|---|---|
| `Shirt_Default` | `CLOTHING_SHIRT_DEFAULT` | Turtleneck selected |
| `Shirt_CropTop` | `CLOTHING_SHIRT_CROPTOP` | Crop-top selected |
| `Gloves` | `CLOTHING_GLOVES` | Gloves selected |

If you add a third shirt: export a third VRM, repeat steps 3–7 to extract the new shirt mesh, name it (e.g. `Shirt_TShirt`), add a `tshirt` entry to `SHIRT_OPTION_MAP` in `viewer.html`, and add a `data-option="tshirt"` button to the shirt section in `viewer.html`.

# 6x6 pickup — vehicle source

The game's truck (`app/src/main/assets/game/models/pickup6x6.glb`) is generated
from these scripts, in game coordinates (+Y up, +Z forward).

**The shipped truck** is `headless/truck.py`, modelled from a five-view
reference sheet. `TRUCK_LITE=1` writes the lighter copy that phones, tablets
and the Low setting load. Needs only Python 3 and numpy:

    python3 -I headless/gen_glb.py ../../app/src/main/assets/game/models/pickup6x6.glb
    TRUCK_LITE=1 python3 -I headless/gen_glb.py ../../app/src/main/assets/game/models/pickup6x6-lite.glb

`headless/mathutils.py` is a small stand-in for
Blender's maths module, and `headless/p6lib.py` writes the glTF directly.

**The previous truck in Blender** (`p6_geom.py`, for editing and portfolio renders;
it is not the model the game ships any more)

1. Scripting tab → open `p6_build.py` → Run Script. Builds the truck into its
   own scene ("Pickup6x6"); nothing else in the open file is touched.
2. Open `p6_render.py` → Run Script → F12. Cycles + OIDN + AgX, micro-bevels,
   orange-peel clear coat, pebbled ABS, edge-worn powder coat, dusty tyres.
   Set `HDRI` at the top for image-based lighting.

If you change dimensions, keep `CAR` in `src/vehicle.js` in step with the
axle positions in `truck.py` — physics reads its wheel layout from `CAR`.

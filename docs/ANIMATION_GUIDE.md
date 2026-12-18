# Progressive 3D flooding and animated evacuation

## What's new in the live simulation

The animated city now uses a **continuous water rise**, instead of showing entire flood surfaces only at the four analytical stage boundaries. Two additional linked camera scenes make representative evacuating pedestrians and cars visible at street level.

![Evacuation beside the flood edge](../results/Flood_Edge_Evacuation.png)

## Demonstration

Open [Aurora_FloodSafe.blend](../project/Aurora_FloodSafe.blend) in Blender 4.5 LTS or newer. Use the Scene selector at the top right.

| Scene | View and recommended frame |
|---|---|
| 01 — Flood emergency / 3D city | Start at frame 1, press Spacebar and watch the water spread as it rises until frame 361. Frame 181 is an intermediate 3 m rise. |
| 02 — FloodSafe / Incident command map | Exact analytical snapshots at frames 1, 121, 241 and 361. The original comparison remains available. |
| 03 — Street-level evacuation | Animated camera following pedestrians and cars on a route through the city. Frame 180 shows the moving group. |
| 04 — Flood-edge evacuation | Camera showing representative pedestrians and vehicles beside advancing floodwater. Frame 235 is a particularly clear view. |

The full 480-frame animation plays at 24 fps. The water rises continuously from 0 m at frame 1 to 6 m at frame 361, then holds at that level while evacuation visuals continue. The visible wet area grows between the four scenario markers. Press Spacebar to pause or resume. Enter the desired frame in the Timeline's Current Frame field.

## Implementation

- Scene-time Geometry Nodes drive continuous rise, per-cell visibility, surface height, smooth cell expansion and depth-dependent materials. A distance-staggered visual arrival delay smooths the front within each two-metre range while retaining the exact calculated extent at the four analytical anchors.
- Continuously evaluated closure thresholds are derived from the existing road-depth samples. Red road markings appear when their modeled closure threshold is reached. Green route overlays are removed when the routes they represent become invalid.
- 42 procedurally modeled representative pedestrians have articulated shoulders, elbows, hips and knees with repeated running cycles. Sixteen stylized vehicles have rotating wheels. Their positions and yaw are animated along sampled model-feasible route segments.
- Static parked-car props that conflict with the representative animation trajectories are hidden to improve the road demonstration.
- The two linked close-up scenes share the same city, rising water and evacuee objects. Their camera viewpoints are independent of the overview and analytical command map.

These visual agents are sample representatives, not individual simulation of all 3,209 synthetic occupants. The animation is a continuous visual stage interpolation, not a hydraulic flow-speed prediction or a full traffic/collision simulation.

## Verification

The final file was reopened in Blender. The exact water-cell counts at the four analytical anchors match the model's area data. For example, the count of visible faces rises from 2,947 at frame 121 (+2 m) to 8,254 at frame 181 (+3 m intermediate) and 13,862 at frame 241 (+4 m). The additional viewpoints are saved as separate scenes. The verifier checked route depth at all 9,828 integer-frame positions of the moving agents; the maximum sampled depth was approximately 0.042 m, below the synthetic 0.25 m closure parameter.

See [animation_validation.json](../results/animation_validation.json) and the [model verification summary](../results/validation.txt).

## Source and reproduction

After generating the original scenario-based .blend following [REPRODUCE.md](REPRODUCE.md), run the animation extension and verifier using the same Blender executable.

```powershell
& $blender --background flood_build/Aurora_FloodSafe.blend --python-exit-code 1 --python flood/animate_evacuation.py -- ./animated_build
& $blender --background animated_build/Aurora_FloodSafe.blend --python-exit-code 1 --python flood/verify_animation.py
& $blender --background animated_build/Aurora_FloodSafe.blend --python-exit-code 1 --python flood/render_animation_views.py -- ./animated_build
```

The input file should be the original scenario-based build, since the enhancement replaces its old 3D water and road overlay meshes.

## How to explain the animation

"Our flood model gives the activation level of every terrain cell connected to the river. In Blender, Geometry Nodes read the current animation frame and continuously increase the visual river stage. Newly connected cells expand progressively and their depth colors change. Road closures update during the rise. The representative people and vehicles move along validated open-route segments using keyframed body and wheel animation. This gives the instructor both the immersive 3D view and the quantitative comparison map at four exact stages."

![Street-level running pedestrians and vehicles](../results/Evacuation_Street_Level.png)

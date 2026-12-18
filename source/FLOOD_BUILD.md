# Rebuild Aurora FloodSafe

Install Blender 4.5 LTS or newer. From this source directory:

1. Generate the baseline Aurora environment following BUILD.md. The workflow produces build/AURORA_District.blend.
2. Set the Blender executable path as in BUILD.md.
3. Compute terrain and evacuation scenarios:
   & $blender --background build/AURORA_District.blend --python-exit-code 1 --python flood/compute_model.py
4. Create the two-scene Blender project:
   & $blender --background build/AURORA_District.blend --python-exit-code 1 --python flood/visualize_model.py -- ./flood_build
5. Check all scenario assignments and Blender stage switching:
   & $blender --background flood_build/Aurora_FloodSafe.blend --python-exit-code 1 --python flood/verify_flood.py
6. Render three views:
   & $blender --background flood_build/Aurora_FloodSafe.blend --python-exit-code 1 --python flood/render_flood.py -- ./flood_build

The source contains Procgen Maps, the Aurora extension, FloodSafe algorithms and the generated model JSON plus terrain grid. The packaged code is GPL-3.0-or-later and includes the upstream license. See BUILD.md for exact upstream repository and commit.

The model is a fictional educational decision-support prototype. It assumes an artificial low-water datum, 5 m terrain cells, a 0.25 m road closure threshold, synthetic resident cohorts and hypothetical shelter capacities. It does not calculate hydraulic flow velocity, validate building structural capacity or provide real emergency guidance.

## Continuous visual simulation extension
After verifying the original scenario build, use:
    & $blender --background flood_build/Aurora_FloodSafe.blend --python-exit-code 1 --python flood/animate_evacuation.py -- ./animated_build
    & $blender --background animated_build/Aurora_FloodSafe.blend --python-exit-code 1 --python flood/verify_animation.py
    & $blender --background animated_build/Aurora_FloodSafe.blend --python-exit-code 1 --python flood/render_animation_views.py -- ./animated_build

The animation reuses the four exact scenario results while displaying interpolated flood growth and representative route animation in three 3D views.

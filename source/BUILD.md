# Source build guide

AURORA District extension uses Blender 4.5 LTS and the bundled Procgen Maps source (GPL-3.0-or-later).

Open PowerShell in the extracted source directory and set the Blender executable path:
    $blender = 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'

Generate the base:
    & $blender --background --factory-startup --python-exit-code 1 --python aurora/build_base.py

Generate the extended city into an existing or new output directory:
    & $blender --background aurora/base.blend --python-exit-code 1 --python aurora/extend_city.py -- ./build

Refine the transit close-up using raycast visibility and save the final scene:
    & $blender --background build/AURORA_District.blend --python-exit-code 1 --python aurora/frame_train.py

Validate animation and scene content:
    & $blender --background build/AURORA_District.blend --python-exit-code 1 --python aurora/validate_scene.py

Render the three views:
    & $blender --background build/AURORA_District.blend --python-exit-code 1 --python aurora/render_views.py -- ./build

The extension scripts use Python provided by Blender. No external packages are required. All original surfaces are generated in Blender and no third-party models are imported by the Aurora extension.

Upstream repository: https://github.com/Beneking102/bene-proggen-maps
Commit: f883ddb59eadcff319d3b28eee59da90d7c8c21f

The bundled upstream code and Aurora extension scripts are distributed under GPL-3.0-or-later. Preserve the upstream notices and see bene-proggen-maps/LICENSE.

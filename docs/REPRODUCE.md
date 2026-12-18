# Reproduce the project

## 1. Open the finished project

The final [Aurora_FloodSafe.blend](../project/Aurora_FloodSafe.blend) includes both scenes and all necessary materials, geometry, stage data and animation. You can open it directly in Blender 4.5 LTS or newer. No Python scripts or add-ons are required to view the finished file.

Blender 4.5.14 LTS was used for the demonstrated build. Install it from the [official Blender website](https://www.blender.org/download/). On Windows, the launcher can use a standard Blender 4.5 installation, a blender.exe on PATH, a local blender folder, or the BLENDER_PATH environment variable. For macOS or Linux, choose File → Open in Blender.

## 2. Clone the repository and prepare the executable

```powershell
git clone https://github.com/jeetendra-k/Floodsense-.git
cd Floodsense-
```

Set the Blender executable path for PowerShell. Adjust it for your installation.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'
& $blender --version
```

For a portable Blender installation, set the full location of its blender.exe. Blender's built-in Python provides NumPy, bpy and mathutils. The upstream project and all added Python scripts are bundled.

## 3. Rebuild the city and scenarios

Execute the following from the repository root. The --background argument runs Blender without the desktop UI. --python-exit-code 1 makes Python script failures return a nonzero CLI exit status.

```powershell
cd source
& $blender --background --factory-startup --python-exit-code 1 --python aurora/build_base.py
& $blender --background aurora/base.blend --python-exit-code 1 --python aurora/extend_city.py -- ./build
& $blender --background build/AURORA_District.blend --python-exit-code 1 --python aurora/frame_train.py
& $blender --background build/AURORA_District.blend --python-exit-code 1 --python flood/compute_model.py
& $blender --background build/AURORA_District.blend --python-exit-code 1 --python flood/visualize_model.py -- ./flood_build
& $blender --background flood_build/Aurora_FloodSafe.blend --python-exit-code 1 --python flood/verify_flood.py
& $blender --background flood_build/Aurora_FloodSafe.blend --python-exit-code 1 --python flood/render_flood.py -- ./flood_build
```

### Expected artifacts

- aurora/base.blend — procedurally generated city before the Aurora additions.
- build/AURORA_District.blend — customized city and infrastructure.
- flood/grid.npz — terrain and connectivity raster.
- flood/model.json — graph, scenarios, routes, demand and destination data.
- flood_build/Aurora_FloodSafe.blend — finished two-scene Blender file.
- flood_build/scenario_results.csv and scenario_results.json — benchmark metrics.
- flood_build/validation.txt — check summary.
- flood_build/FloodSafe_3D_City.png, FloodSafe_4m_Command_Map.png and FloodSafe_6m_Command_Map.png — rendered views.

The fixed random seed and pinned upstream source give the same modeled layout and scenario metrics. Small visual differences are possible across operating systems, render devices and Blender versions.

## 4. Run the numerical model again without rendering

Once the customized Aurora city has been built, only the following is needed to recompute the stored scenario data:

```powershell
& $blender --background build/AURORA_District.blend --python-exit-code 1 --python flood/compute_model.py
```

Recreate the visualization and run the verifier afterward if the stored scene should reflect any changed model parameters.

## 5. Adjust experimental settings

The core definitions are in source/flood/compute_model.py and source/flood/flood_solver.py.

| Model parameter | Current value/location |
|---|---|
| Random seed | 38, source/aurora/build_base.py |
| Raster spacing | 5 m, axis in compute_model.py |
| Stage rises | 0, 2, 4, 6 m, compute_model.py |
| River reference offset | −3.7 m from sampled centerline height, compute_model.py |
| Road closure rule | maximum depth >= 0.25 m, road_states in flood_solver.py |
| Road sampling interval | approximately 2.5 m maximum, road_states |
| Regular shelter count | up to six, compute_model.py |
| Shelter capacity | ceil(1.15 × synthetic population / shelter count), compute_model.py |
| Candidate minimum floors | three, compute_model.py |
| Refuge height clearance | 3 m above modeled water surface, compute_model.py |
| Maximum proposed refuges | three, place_refuges in flood_solver.py |
| Minimum refuge spacing | 60 m, place_refuges |
| Road route cost | length × (1 + 4 × depth + assigned demand / 400), dijkstra |

Rates and thresholds are hypothetical educational parameters. Any experimental changes require regenerating the model and scene before presenting the updated results. The visualizer currently expects exactly the four named stages that correspond to its Timeline and stage labels.

## 6. Validate the supplied data

All four generated scenarios passed the verifier, summarized in [results/validation.txt](../results/validation.txt). The validation checks connectivity of allocated routes, excluded closed links, destination capacities, origin-level total conservation, monotonic inundated area and stage visibility. It does not validate actual hydraulic behavior or building suitability.

## 7. Linux/macOS equivalent

Run Blender from its installed executable or application bundle. Use the same arguments from the source directory. For example, if blender is available on PATH:

```bash
cd source
blender --background --factory-startup --python-exit-code 1 --python aurora/build_base.py
blender --background aurora/base.blend --python-exit-code 1 --python aurora/extend_city.py -- ./build
blender --background build/AURORA_District.blend --python-exit-code 1 --python aurora/frame_train.py
blender --background build/AURORA_District.blend --python-exit-code 1 --python flood/compute_model.py
blender --background build/AURORA_District.blend --python-exit-code 1 --python flood/visualize_model.py -- ./flood_build
blender --background flood_build/Aurora_FloodSafe.blend --python-exit-code 1 --python flood/verify_flood.py
blender --background flood_build/Aurora_FloodSafe.blend --python-exit-code 1 --python flood/render_flood.py -- ./flood_build
```

The renderer attempts OptiX and uses CPU if the selected GPU configuration is unavailable. The build does not require a paid service.

## Progressive 3D animation extension

After building the original four-scenario scene and running its verification, run the new extension using the original generated file as input:

```powershell
& $blender --background flood_build/Aurora_FloodSafe.blend --python-exit-code 1 --python flood/animate_evacuation.py -- ./animated_build
& $blender --background animated_build/Aurora_FloodSafe.blend --python-exit-code 1 --python flood/verify_animation.py
& $blender --background animated_build/Aurora_FloodSafe.blend --python-exit-code 1 --python flood/render_animation_views.py -- ./animated_build
```

The extension creates the updated project with four scenes. See [ANIMATION_GUIDE.md](ANIMATION_GUIDE.md) for animation behavior, validation and limitations. The quantitative scenario results remain unchanged.

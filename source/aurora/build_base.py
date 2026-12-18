"""Build the upstream procedural city using the custom AURORA district preset."""
import sys
from pathlib import Path
from dataclasses import replace

import bpy
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'bene-proggen-maps'))
import procgen_maps
from procgen_maps.config import presets, settings as config
from procgen_maps.generators import city
from procgen_maps.materials import city_mat
from procgen_maps.ui import operators

SEED = 38
def configure():
    presets.PRESETS['METROPOLE'] = replace(presets.PRESETS['METROPOLE'],
        name='Aurora District', radius=320.0, block_size=43.0, building_height_range=(12.0, 93.0),
        zone_ratios={'residential': 0.35, 'commercial': 0.37, 'industrial': 0.08, 'park': 0.20},
        density=0.86, prop_density=0.60, seed=SEED)
    config.TERRAIN_DEFAULT_RESOLUTION = 350
    config.TERRAIN_DEFAULT_MAX_HEIGHT = 16.0

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    procgen_maps.register()
    configure()
    scene = bpy.context.scene
    p = scene.procgen_maps
    p.preset = 'METROPOLE'
    p.seed = SEED
    p.lighting_preset = 'GOLDEN_HOUR'
    p.haze_strength = 0.14
    assert bpy.ops.procgen_maps.generate_terrain() == {'FINISHED'}
    preset = presets.get_preset('METROPOLE')
    terrain = operators._get_terrain_params(scene)
    city_mat.get_or_create_city_material()
    result = city.generate_city(preset, terrain, SEED, operators._root_collection(),
        progress=lambda progress, label: print(f'AURORA base {progress:.0%}: {label}', flush=True))
    operators._assign_city_material(result['building_objects'])
    scene['upstream'] = 'https://github.com/Beneking102/bene-proggen-maps'
    scene['upstream_commit'] = 'f883ddb59eadcff319d3b28eee59da90d7c8c21f'
    scene['environment_seed'] = SEED
    print(f"BASE: {len(result['building_objects'])} buildings, {len(result['street_graph'].edges)} street segments; {len(bpy.data.objects)} objects", flush=True)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'base.blend'), compress=True)

if __name__ == '__main__':
    main()

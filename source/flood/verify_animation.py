"""Check continuous stage geometry and every integer-frame representative route."""
import sys
from pathlib import Path
import json
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT.parent/'aurora'))
from build_base import configure,procgen_maps,operators
from procgen_maps.generators.terrain import sample_world_height
from flood_solver import FloodGrid

output=Path(bpy.data.filepath).parent
audit=json.loads((output/'animation_validation.json').read_text())
model=json.loads((ROOT/'model.json').read_text())
d=np.load(ROOT/'grid.npz')
grid=FloodGrid(d['axis'],d['elevation'],d['river_level'],d['activation'],5.)
world=bpy.data.scenes['01 | Flood emergency / 3D city']
board=bpy.data.scenes['02 | FloodSafe / Incident command map']
street=bpy.data.scenes['03 | Street-level evacuation']
edge=bpy.data.scenes['04 | Flood-edge evacuation']
configure()
if not hasattr(world,'procgen_maps'):procgen_maps.register()
if bpy.context.window:bpy.context.window.scene=world
params=operators._get_terrain_params(world)
def height(x,y):return float(sample_world_height(x,y,params))
def stage_at(f):return max(0.,min(6.,(f-1)/60))
def depth_at(x,y,f):
    wet,level=grid.sample((x,y),stage_at(f))
    return max(0.,level-height(x,y)-.05) if wet else 0.

water=bpy.data.objects['Progressive inundation surface | 5m river-connected cells']
assert water.name in world.objects and water.name in street.objects and water.name in edge.objects
assert water.name not in board.objects
assert street.camera.name.startswith('03 |') and edge.camera.name.startswith('04 |')
for s in model['stages']:
    frame=int(1+s['stage']*60);world.frame_set(frame)
    obj=water.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=obj.to_mesh()
    count=len(mesh.polygons);obj.to_mesh_clear()
    expected=s['metrics']['flooded_area_m2']//25
    assert count==expected,(frame,count,expected)
    print('PASS exact scenario water count',frame,count,flush=True)
# Count non-anchor stages from the audit and verify sustained intermediate growth.
counts=audit['water_frames']
assert all(a['visible_faces']<=b['visible_faces'] for a,b in zip(counts,counts[1:]))
assert len(set(x['visible_faces'] for x in counts[:12]))>=10
people=vehicles=0
worst=0.;checked=0
for data in audit['agents']:
    obj=world.objects[data['name']]
    curves={fc.array_index:fc for fc in obj.animation_data.action.fcurves if fc.data_path=='location'}
    assert len(curves)==3
    assert data['distance_m']>0
    if data['type']=='person':
        people+=1
        assert any('hip' in c.name and c.animation_data for c in obj.children)
    else:vehicles+=1
    for f in range(data['start'],data['end']+1):
        x,y=(curves[k].evaluate(f) for k in (0,1))
        water_depth=depth_at(x,y,f)
        worst=max(worst,water_depth);checked+=1
        assert water_depth<.25,(obj.name,f,water_depth)
assert people>20 and vehicles>6
audit['verified_integer_frames']=checked
audit['max_depth_at_integer_frames_m']=round(worst,5)
audit['pedestrian_count']=people
audit['vehicle_count']=vehicles
audit['verification']='PASS: retained scene data, exact raster counts at all four anchors, monotonic intermediate water, moving agents and continuous integer-frame depth checks.'
(output/'animation_validation.json').write_text(json.dumps(audit,indent=2))
print('PASS street and flood-edge camera scenes; people',people,'vehicles',vehicles,'actor frame checks',checked,'max depth',worst,flush=True)

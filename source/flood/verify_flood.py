from pathlib import Path
import json,sys
import bpy,numpy as np
ROOT=Path(__file__).resolve().parent
model=json.loads((ROOT/'model.json').read_text())
grid=np.load(ROOT/'grid.npz')
total=model['population']
previous=-1
for scenario in model['stages']:
    metric=scenario['metrics'];stage=scenario['stage']
    edges=scenario['edges'];pop=0
    capacities={s['node']:s['capacity'] for s in scenario['shelters']+scenario['refuges']}
    load={};allocated_by_origin={}
    for a in scenario['allocation']:
        assert all(not edges[str(edge)]['closed'] for edge in a['edges'])
        assert a['nodes'][0]==a['origin'] and a['nodes'][-1]==a['shelter']
        for edge,p,q in zip(a['edges'],a['nodes'],a['nodes'][1:]):
            e=edges[str(edge)];assert {e['a'],e['b']}=={p,q}
        pop+=a['people'];load[a['shelter']]=load.get(a['shelter'],0)+a['people']
        allocated_by_origin[a['origin']]=allocated_by_origin.get(a['origin'],0)+a['people']
    assert pop==metric['final_assigned']
    assert pop+sum(scenario['unassigned'].values())==total
    assert all(n<=capacities[s] for s,n in load.items())
    for origin,n in model['origins'].items():
        assert allocated_by_origin.get(int(origin),0)+scenario['unassigned'].get(origin,0)==n
    assert metric['flooded_area_m2']>=previous
    previous=metric['flooded_area_m2']
    print('PASS',stage,'m: route edge connectivity, closure exclusion, capacity, population conservation and monotonic area',flush=True)
board=bpy.data.scenes['02 | FloodSafe / Incident command map']
world=bpy.data.scenes['01 | Flood emergency / 3D city']
board.camera.data.ortho_scale=1260
for i in range(4):
    f=1+120*i
    for scene in (board,world):scene.frame_set(f)
    for j in range(4):
        col=bpy.data.collections[f'Scenario {j+1} | +{model["stages"][j]["stage"]:.0f} m | map']
        assert all(obj.hide_render==(j!=i) for obj in col.objects)
    print('PASS Blender scenario switching frame',f,flush=True)
for sc in (world,board):sc.frame_set(241)
if bpy.context.window:bpy.context.window.scene=board
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True)
out=Path(bpy.data.filepath).parent
(out/'validation.txt').write_text('PASS: 4 scenarios, road path connectivity, excluded closed links, shelter/refuge capacity, origin population conservation, nondecreasing inundation extent, and correct Blender stage visibility.\n')

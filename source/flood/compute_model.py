import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'aurora'))
from build_base import configure, procgen_maps, presets, city, operators, SEED
from procgen_maps.generators.terrain import sample_world_height
from flood_solver import *
import bpy,json,collections
configure()
if not hasattr(bpy.context.scene,'procgen_maps'):procgen_maps.register()
scene=bpy.context.scene
params=operators._get_terrain_params(scene)
plan=city.plan_city(presets.get_preset('METROPOLE'),params,SEED)
graph=plan.street_graph
def height(x,y):return sample_world_height(x,y,params)
axis=np.arange(-340,341,5.0);n=len(axis)
xx,yy=np.meshgrid(axis,axis)
terrain=bpy.data.objects['ProcgenMaps_Terrain']
coords=np.empty(len(terrain.data.vertices)*3,dtype=np.float32);terrain.data.vertices.foreach_get('co',coords)
res=round(math.sqrt(len(terrain.data.vertices)))
z=coords.reshape(res,res,3)[:,:,2]
half=params.world_size/2;spacing=params.world_size/(res-1)
gx=np.clip((xx+half)/spacing,0,res-1.001);gy=np.clip((yy+half)/spacing,0,res-1.001)
ix=gx.astype(int);iy=gy.astype(int);fx=gx-ix;fy=gy-iy
elev=(1-fx)*(1-fy)*z[iy,ix]+fx*(1-fy)*z[iy,ix+1]+(1-fx)*fy*z[iy+1,ix]+fx*fy*z[iy+1,ix+1]
river=plan.river
rp=sorted(river.points,key=lambda p:p[1])
river_x=np.interp(axis,[p[1] for p in rp],[p[0] for p in rp])
river_level=np.array([height(x,y)-3.7 for x,y in zip(river_x,axis)])
sources=np.abs(xx-river_x[:,None])<=max(river.half_width,5)
grid=build_grid(axis,elev,river_level,sources)
nodes=graph.nodes
allowed=set()
for a,b,k in graph.edges:
    if k!='country':allowed.update((a,b))
# Distribute shelters across high-lying street nodes; fixed capacities total
# 115% of synthetic daytime occupants.
origins=collections.defaultdict(int)
refuge_candidates={}
for p in plan.all_building_plans:
    x=sum(q[0] for q in p.footprint)/len(p.footprint);y=sum(q[1] for q in p.footprint)/len(p.footprint)
    if math.hypot(x,y)>325:continue
    node=min(allowed,key=lambda i:math.dist(nodes[i],(x,y)))
    pop=round(min(120,max(15,p.floors*3.5)))
    origins[node]+=pop
    if p.floors>=3:
        width=max(q[0] for q in p.footprint)-min(q[0] for q in p.footprint)
        length=max(q[1] for q in p.footprint)-min(q[1] for q in p.footprint)
        roof=height(x,y)+p.floors*p.floor_height
        capacity=min(300,max(pop,int(width*length/5)))
        if node not in refuge_candidates or refuge_candidates[node]['capacity']<capacity:
            refuge_candidates[node]={'capacity':capacity,'position':[x,y,roof],'roof':roof}
population=sum(origins.values())
candidates=[]
for i in allowed:
    x,y=nodes[i]
    if math.hypot(x,y)>315 or river.contains(x,y,20):continue
    wet,lvl=grid.sample((x,y),5.0)
    margin=height(x,y)-lvl
    candidates.append((not wet,margin,i))
shelter_ids=[]
for _,_,i in sorted(candidates,reverse=True):
    if all(math.dist(nodes[i],nodes[j])>115 for j in shelter_ids):
        shelter_ids.append(i)
        if len(shelter_ids)==6:break
shelters=[{'node':i,'capacity':math.ceil(population*1.15/len(shelter_ids))} for i in shelter_ids]
print('GRID',grid.elevation.min(),grid.elevation.max(),'SHELTERS',[(i,nodes[i]) for i in shelter_ids],'PEOPLE',population,flush=True)
base_edges=road_states(graph,grid,0,height)
baseline,_,_=allocate(origins,shelters,base_edges,False)
stages=[]
for stage in [0.,2.,4.,6.]:
    edges=road_states(graph,grid,stage,height)
    avail=[s for s in shelters if not (grid.sample(nodes[s['node']],stage)[0] and (grid.sample(nodes[s['node']],stage)[1]-height(*nodes[s['node']]))>=.25)]
    alloc,flow,left=allocate(origins,avail,edges,True)
    assigned=sum(a['people'] for a in alloc)
    safe_baseline=evaluate_baseline([a for a in baseline if a['shelter'] in {s['node'] for s in avail}],edges)
    metrics={'stage_m':stage,'closed_edges':sum(e['closed'] for e in edges.values()),'safe_assigned':assigned,'baseline_safe':safe_baseline,'unassigned':population-assigned,'flooded_area_m2':int(np.count_nonzero(grid.depth(stage)>.05)*grid.step**2),'open_shelters':len(avail),'route_count':len(alloc)}
    eligible={}
    for node,site in refuge_candidates.items():
        x,y,z=site['position']
        wet,level=grid.sample((x,y),stage)
        if z >= level+3:
            eligible[node]=site['capacity']
    hubs,extra,new_flow,residual=place_refuges(left,avail,edges,eligible,nodes,flow,
        capacity_by_node=eligible)
    for hub in hubs:
        hub['position']=refuge_candidates[hub['node']]['position']
    recovered=sum(a['people'] for a in extra)
    metrics.update({'temporary_refuges':len(hubs),'refuge_assigned':recovered,
                    'final_assigned':assigned+recovered,'final_unassigned':population-assigned-recovered})
    assert assigned+recovered+sum(residual.values())==population
    assert all(not edges[i]['closed'] for a in alloc+extra for i in a['edges'])
    print('SCENARIO',metrics,flush=True)
    stages.append({'stage':stage,'edges':edges,'allocation':alloc+extra,'flow':new_flow,'unassigned':residual,'metrics':metrics,'shelters':avail,'refuges':hubs})
out=Path(__file__).resolve().parent
np.savez_compressed(out/'grid.npz',axis=grid.axis,elevation=grid.elevation,river_level=grid.river_level,activation=grid.activation)
(out/'model.json').write_text(json.dumps({'nodes':nodes,'origins':dict(origins),'shelters':shelters,'population':population,'stages':stages},indent=2))

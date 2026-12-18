"""Create the FloodSafe 3D city and operational map in Blender. GPL-3.0-or-later."""
from pathlib import Path
import sys,json,math
import numpy as np
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT.parent/'aurora'))
from build_base import configure,procgen_maps,presets,operators,city,SEED
from procgen_maps.generators.terrain import sample_world_height
from flood_solver import FloodGrid
configure()
world=bpy.context.scene
if not hasattr(world,'procgen_maps'):procgen_maps.register()
params=operators._get_terrain_params(world)
plan=city.plan_city(presets.get_preset('METROPOLE'),params,SEED)
def height(x,y):return sample_world_height(x,y,params)
OUT=Path(sys.argv[sys.argv.index('--')+1]).resolve()
OUT.mkdir(parents=True,exist_ok=True)
model=json.loads((ROOT/'model.json').read_text())
data=np.load(ROOT/'grid.npz')
grid=FloodGrid(data['axis'],data['elevation'],data['river_level'],data['activation'],5.)
nodes=model['nodes'];population=model['population']
stages=model['stages']
world.name='01 | Flood emergency / 3D city'
board=bpy.data.scenes.new('02 | FloodSafe / Incident command map')
board.frame_start=world.frame_start=1;board.frame_end=world.frame_end=480
board.render.fps=world.render.fps=24
board.world=bpy.data.worlds.new('FloodSafe map environment')
board.world.use_nodes=True
board.world.node_tree.nodes.get('Background').inputs[0].default_value=(.005,.01,.02,1)
board.world.node_tree.nodes.get('Background').inputs[1].default_value=.15
for sc in (world,board):
    sc.timeline_markers.clear()
    for i,stage in enumerate(stages):sc.timeline_markers.new(f'Rise +{stage["stage"]:.0f} m | scenario {i+1}',frame=1+i*120)

def col(name,parent):
    c=bpy.data.collections.new(name);parent.children.link(c);return c
main=col('FLOODSAFE | Disaster response simulation',world.collection)
dashboard=col('FLOODSAFE | Terrain and road intelligence',board.collection)
static=col('Base map, legends and occupant origins',dashboard)
stage_names=['LOW WATER','RISING FLOOD','SEVERE FLOOD','EXTREME FLOOD']

def srgb(hexcode):
    hexcode=hexcode.strip('#')
    rgb=[int(hexcode[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(c/12.92 if c<.04045 else ((c+.055)/1.055)**2.4 for c in rgb)

def mat(name,color,emission=True,rough=.6):
    m=bpy.data.materials.new(name);c=srgb(color);m.diffuse_color=(*c,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*c,1)
    p.inputs['Roughness'].default_value=rough
    p.inputs['Emission Color'].default_value=(*c,1)
    p.inputs['Emission Strength'].default_value=1 if emission else .15
    if emission:
        p.inputs['Base Color'].default_value=(0,0,0,1)
    return m

bg=mat('FS | Ink','091724');panel=mat('FS | Panel','102738')
barbg=mat('FS | Bar background','263B4A')
muted=mat('FS | Muted labels','9DB4C5');white=mat('FS | Primary text','E5F4F8')
build=mat('FS | Building blocks','3A566C');build_edge=mat('FS | Building lines','648199')
road=mat('FS | Neutral road network','415464');red=mat('FS | Closed roads','FF655C')
green=mat('FS | Feasible road route','4DE0B0');gold=mat('FS | Upper floor refuge','FFCA78')
dim=mat('FS | Fixed route score','6F8CA6');point=mat('FS | Origin','A8C3D1')
water_mats=[mat('FS | Shallow water','276F98'),mat('FS | Medium depth','1C9AC6'),mat('FS | Deep water','2761BA')]
world_water=[mat('FS | Shallow visible flood','479CCA',False,.27),mat('FS | Flood water','177EA9',False,.24),mat('FS | Deep inundation','283F9E',False,.23)]
terrain_mats=[mat('FS | Terrain elevation '+str(i),c) for i,c in enumerate(['102C3E','17374A','1D4050','254C5A'])]
world_red=mat('FS | Hazard red','E84335');world_green=mat('FS | Route green','45E6AD')
world_gold=mat('FS | Refuge beacon','FFB84B')

class Mesh:
    def __init__(self,name,material,collection):
        self.name=name;self.mat=material;self.col=collection;self.verts=[];self.faces=[]
    def quad(self,coords):
        a=len(self.verts);self.verts.extend(coords);self.faces.append((a,a+1,a+2,a+3))
    def rect(self,x0,y0,x1,y1,z):
        self.quad([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)])
    def circle(self,x,y,r,z,segments=20):
        a=len(self.verts);self.verts.append((x,y,z))
        self.verts.extend((x+r*math.cos(i*math.tau/segments),y+r*math.sin(i*math.tau/segments),z) for i in range(segments))
        self.faces.extend((a,a+1+i,a+1+(i+1)%segments) for i in range(segments))
    def line(self,p,q,width,z=None):
        dx=q[0]-p[0];dy=q[1]-p[1];d=math.hypot(dx,dy)
        if d<.001:return
        nx=-dy/d*width*.5;ny=dx/d*width*.5
        a=p[2] if z is None else z;b=q[2] if z is None else z
        self.quad([(p[0]-nx,p[1]-ny,a),(q[0]-nx,q[1]-ny,b),(q[0]+nx,q[1]+ny,b),(p[0]+nx,p[1]+ny,a)])
    def finish(self):
        if not self.verts:return None
        d=bpy.data.meshes.new(self.name);d.from_pydata(self.verts,[],self.faces);d.update()
        o=bpy.data.objects.new(self.name,d);self.col.objects.link(o);d.materials.append(self.mat);return o

def rect(name,x0,y0,x1,y1,z,material,collection):
    m=Mesh(name,material,collection);m.rect(x0,y0,x1,y1,z);return m.finish()

def disk(name,x,y,r,z,material,collection):
    m=Mesh(name,material,collection);m.circle(x,y,r,z);return m.finish()

def label(name,body,x,y,size,material,collection,z=12,align='LEFT'):
    d=bpy.data.curves.new(name,'FONT');d.body=str(body);d.size=size;d.align_x=align
    o=bpy.data.objects.new(name,d);collection.objects.link(o);o.location=(x,y,z);d.materials.append(material);return o

def visible_at(obj,i):
    if not obj:return
    start=1+i*120;end=start+119
    for frame,shown in [(1,i==0),(max(1,start-1),False),(start,True),(end,True),(end+1,False)]:
        # Stage 0 has no preceding hidden frame.
        if i==0 and frame==1:shown=True
        obj.hide_render=not shown;obj.hide_viewport=not shown
        obj.keyframe_insert('hide_render',frame=frame)
        obj.keyframe_insert('hide_viewport',frame=frame)

def show_collection(c,i):
    for o in c.objects:visible_at(o,i)

def setup_scenario(sc,camera):
    sc.camera=camera;sc.render.resolution_x=1800;sc.render.resolution_y=1125
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
    sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.use_denoising=True
    sc.render.film_transparent=False

def make_cam(name,sc,collection,location,target,lens=40,ortho=None):
    d=bpy.data.cameras.new(name);d.clip_end=4000
    o=bpy.data.objects.new(name,d);collection.objects.link(o);o.location=location
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    if ortho:d.type='ORTHO';d.ortho_scale=ortho
    else:d.lens=lens
    sc.camera=o;return o

# Separate operational map is a Blender scene, with editable vector geometry.
rect('Full dashboard backdrop',-500,-450,900,450,-3,bg,static)
rect('Map panel',-350,-350,350,350,-2,panel,static)
rect('Analytics panel',363,-350,790,350,-2,panel,static)
label('Dashboard title','AURORA FLOODSAFE',-350,365,24,white,static)
label('Dashboard subtitle','TERRAIN INTELLIGENCE / EVACUATION DECISION SUPPORT',-350,347,10,muted,static)
label('Prototype note','SYNTHETIC SCENARIOS     |     Population and capacities are modeled assumptions',-350,-377,11,muted,static)
label('North arrow','N',325,319,16,white,static,align='CENTER')
arrow=Mesh('North arrow',white,static);arrow.line((325,298),(325,313),1.6,10);arrow.line((325,313),(321,306),1.6,10);arrow.line((325,313),(329,306),1.6,10);arrow.finish()
relief=[Mesh('Elevation band '+str(i),m,static) for i,m in enumerate(terrain_mats)]
axis=grid.axis;step=grid.step
for j,y in enumerate(axis):
    for k,x in enumerate(axis):
        band=min(3,max(0,int((grid.elevation[j,k]-2)/3)))
        relief[band].rect(x-step/2,y-step/2,x+step/2,y+step/2,0)
for m in relief:m.finish()
buildings=Mesh('Building footprints',build,static)
for p in plan.all_building_plans:
    xs=[q[0] for q in p.footprint];ys=[q[1] for q in p.footprint]
    if abs(sum(xs)/len(xs))>340 or abs(sum(ys)/len(ys))>340:continue
    buildings.rect(min(xs),min(ys),max(xs),max(ys),2)
buildings.finish()
roads=Mesh('Complete street network',road,static)
for e in stages[0]['edges'].values():roads.line(nodes[e['a']],nodes[e['b']],2.0,3)
roads.finish()
# Scale bar and legend are static and remain legible regardless of stage.
scale=Mesh('Scale 100 m',white,static);scale.line((-330,-320),(-230,-320),2,11);scale.line((-330,-326),(-330,-314),1.5,11);scale.line((-230,-326),(-230,-314),1.5,11);scale.finish()
label('Scale text','100 m',-280,-339,10,white,static,align='CENTER')
# Camera / scene setup: top orthographic projection, real editable scene.
mapcam=make_cam('Command map | Orthographic',board,static,(216,0,1100),(216,0,0),ortho=1260)
setup_scenario(board,mapcam)
board.view_settings.view_transform='Standard';board.view_settings.look='None'
board.view_settings.exposure=0;board.view_settings.gamma=1
worldcam=make_cam('Flood aerial | Impact overview',world,main,(-590,-695,570),(0,-25,14),39)
setup_scenario(world,worldcam)
world.render.filepath='//Flood_city.png';board.render.filepath='//Flood_command.png'
world['FloodSafe methodology']='Synthetic terrain-connected flood stages; capacity-aware road Dijkstra; proposed upper-floor refuge coverage'
world['FloodSafe model population']=population
board['Map controls']='Timeline frames 1,121,241,361 correspond to independent +0,+2,+4,+6 m rise scenarios.'
board['Scope']='Fictional city, synthetic occupants, hypothetical capacities. No hydraulic or structural certification.'

def flood_geometry(stage,i,map_col,city_col):
    depth=grid.depth(stage)
    m1=[Mesh('Inundation depth class '+str(b+1),m,map_col) for b,m in enumerate(water_mats)]
    m2=[Mesh('3D river-connected flood surface depth '+str(b+1),m,city_col) for b,m in enumerate(world_water)]
    for j,k in zip(*np.nonzero(depth>.05)):
        x,y=axis[k],axis[j];h=depth[j,k];band=0 if h<.5 else 1 if h<2 else 2
        m1[band].rect(x-step/2,y-step/2,x+step/2,y+step/2,1)
        zlo=float(np.interp(y-step/2,axis,grid.river_level)+stage+.04)
        zhi=float(np.interp(y+step/2,axis,grid.river_level)+stage+.04)
        m2[band].quad([(x-step/2,y-step/2,zlo),(x+step/2,y-step/2,zlo),(x+step/2,y+step/2,zhi),(x-step/2,y+step/2,zhi)])
    for m in m1+m2:m.finish()

def bar_chart(c,metric):
    rows=[('Fixed shortest-path plan',metric['baseline_safe'],dim),
          ('Flood-aware routes',metric['safe_assigned'],green),
          ('Routes + proposed refuges',metric['final_assigned'],gold)]
    for idx,(name,value,color) in enumerate(rows):
        y=101-idx*49
        label('Comparison label '+name,name,383,y,11.8,white,c)
        label('Comparison value '+name,f'{value:,}',770,y,12.5,white,c,align='RIGHT')
        rect('Comparison track '+name,383,y-17,770,y-5,5,barbg,c)
        if value:
            rect('Comparison fill '+name,383,y-17,383+387*value/population,y-5,6,color,c)
    label('Comparison denominator',f'Modeled population: {population:,}',383,-47,10.8,muted,c)

def agent(c,alloc,i,k):
    if len(alloc['nodes'])<2:return
    p=[Vector((*nodes[node],10.0)) for node in alloc['nodes']]
    lens=[0.]
    for a,b in zip(p,p[1:]):lens.append(lens[-1]+(b-a).length)
    # A single token represents one cohort, with path-distance interpolation.
    if lens[-1]<1:return
    o=disk('Animated cohort '+str(k),0,0,2.7,0,gold if alloc.get('temporary') else green,c)
    start=1+i*120;end=start+119
    for frame in range(start+2,end-1,3):
        t=(frame-start-2)/(end-start-3)*lens[-1]
        j=next((j for j in range(1,len(lens)) if lens[j]>=t),len(lens)-1)
        f=(t-lens[j-1])/max(.01,lens[j]-lens[j-1])
        o.location=p[j-1].lerp(p[j],f);o.keyframe_insert('location',frame=frame)
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'

for i,scenario in enumerate(stages):
    stage=scenario['stage'];metrics=scenario['metrics']
    mc=col(f'Scenario {i+1} | +{stage:.0f} m | map',dashboard)
    cc=col(f'Scenario {i+1} | +{stage:.0f} m | city',main)
    flood_geometry(stage,i,mc,cc)
    closed=Mesh('Impassable streets',red,mc);flow=Mesh('Selected dry route network',green,mc)
    wclosed=Mesh('Closure marking in 3D',world_red,cc);wflow=Mesh('Evacuation route in 3D',world_green,cc)
    for key,e in scenario['edges'].items():
        a=nodes[e['a']];b=nodes[e['b']]
        if e['closed']:
            closed.line(a,b,3.2,4)
            # Subdivide to follow terrain and keep the closure symbol above the flood.
            count=max(2,math.ceil(e['length']/8))
            points=[]
            for t in np.linspace(0,1,count):
                x=a[0]+(b[0]-a[0])*t;y=a[1]+(b[1]-a[1])*t
                wet,level=grid.sample((x,y),stage)
                z=max(height(x,y)+.3,level+.3 if wet else -100)
                points.append((x,y,z))
            for p,q in zip(points,points[1:]):wclosed.line(p,q,2.3)
        demand=scenario['flow'].get(key,0)
        if demand:
            width=2.0+min(3.5,demand/95)
            flow.line(a,b,width,5)
            count=max(2,math.ceil(e['length']/8))
            pts=[]
            for t in np.linspace(0,1,count):
                x=a[0]+(b[0]-a[0])*t;y=a[1]+(b[1]-a[1])*t
                pts.append((x,y,height(x,y)+.24))
            for p,q in zip(pts,pts[1:]):wflow.line(p,q,2.1)
    for m in (closed,flow,wclosed,wflow):m.finish()
    # People who still have no assigned destination are marked at their graph node.
    origins=Mesh('Occupant origins',point,mc);stranded=Mesh('Unassigned occupant origins',red,mc)
    for node,people in model['origins'].items():
        x,y=nodes[int(node)];remaining=scenario['unassigned'].get(node,0)
        (stranded if remaining else origins).circle(x,y,2.5+min(3,people/100),6)
    origins.finish();stranded.finish()
    open_ids={s['node'] for s in scenario['shelters']}
    for j,s in enumerate(model['shelters']):
        x,y=nodes[s['node']];material=green if s['node'] in open_ids else red
        disk('Shelter marker '+str(j+1),x,y,8.5,7,material,mc)
        disk('Shelter marker inner '+str(j+1),x,y,5.5,8,bg,mc)
        label('Shelter id '+str(j+1),f'S{j+1}',x+9,y+4,10,white,mc,z=9)
        wet,level=grid.sample((x,y),stage)
        h=max(height(x,y)+.4,level+.4 if wet else 0)
        disk('Shelter site '+str(j+1),x,y,7,h,world_green if s['node'] in open_ids else world_red,cc)
    for j,s in enumerate(scenario['refuges']):
        x,y=nodes[s['node']]
        capacity=s['capacity'];assigned=s['assigned']
        disk('Proposed refuge '+str(j+1),x,y,10,8,gold,mc)
        disk('Proposed refuge center '+str(j+1),x,y,6,9,bg,mc)
        label('Refuge id '+str(j+1),f'R{j+1}',x+11,y+5,11,gold,mc,z=10)
        px,py,pz=s['position']
        disk('Proposed upper floor refuge '+str(j+1),px,py,6,pz+.7,world_gold,cc)
        # Vertical signaling mast is a marker, not modeled structural work.
        beam=Mesh('Refuge beacon '+str(j+1),world_gold,cc)
        for sx,sy in [(1,0),(0,1)]:
            beam.quad([(px-sx,py-sy,pz+.8),(px+sx,py+sy,pz+.8),(px+sx,py+sy,pz+10),(px-sx,py-sy,pz+10)])
        beam.finish()
    for k,alloc in enumerate(sorted(scenario['allocation'],key=lambda a:-a['people'])[:14]):agent(mc,alloc,i,k)
    # Analytical sidebar.
    label('Stage label',f'SCENARIO {i+1:02d} / 04',383,323,12,muted,mc)
    label('Stage title',stage_names[i],383,292,23,white,mc)
    label('Stage rise',f'+{stage:.0f} m',383,236,46,water_mats[1] if i else green,mc)
    label('Stage explanation','Rise from modeled low-water datum',383,216,11,muted,mc)
    label('Closed road statistic',f'{metrics["closed_edges"]} / {len(scenario["edges"])} roads closed',383,181,15,red if metrics['closed_edges'] else green,mc)
    label('Area statistic',f'{metrics["flooded_area_m2"]/10000:.1f} ha inundated',383,158,13,white,mc)
    label('Shelter statistic',f'{metrics["open_shelters"]} of 6 shelters available',383,137,13,white,mc)
    bar_chart(mc,metrics)
    newly=metrics['final_assigned']-metrics['baseline_safe']
    label('Incremental benefit',f'+{newly:,} additional assignments',383,-69,17,gold,mc)
    label('Residual',f'{metrics["final_unassigned"]:,} still unassigned',383,-94,15,red if metrics['final_unassigned'] else green,mc)
    label('Proposed sites',f'{metrics["temporary_refuges"]} upper-floor refuge sites selected',383,-118,12,white,mc)
    if scenario['refuges']:
        description='  /  '.join(f'R{j+1}: {s["assigned"]}/{s["capacity"]}' for j,s in enumerate(scenario['refuges']))
        label('Refuge occupancy',description,383,-137,11,muted,mc)
    else:
        label('Refuge occupancy','Additional refuge intervention unnecessary',383,-137,11,muted,mc)
    label('Legend header','MAP LEGEND',383,-172,13,white,mc)
    for j,(name,material) in enumerate([('0.05–0.50 m depth',water_mats[0]),('0.50–2.00 m depth',water_mats[1]),('Over 2 m depth',water_mats[2]),('Blocked road / unassigned origin',red),('Assigned route / open shelter',green),('Proposed vertical refuge',gold)]):
        y=-194-j*23
        rect('Legend swatch '+name,383,y-2,400,y+11,8,material,mc)
        label('Legend '+name,name,410,y,11,white,mc)
    label('Decision disclaimer','Independent stage tests; educational scenario model.',383,-337,9.8,muted,mc)
    show_collection(mc,i);show_collection(cc,i)

# Open in the visually readable severe response map by default. Main city remains
# available in the scene selector. Both are keyed to the same four stage frames.
for sc in (world,board):
    sc.frame_set(241)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.type='SOLID'
            area.spaces.active.shading.color_type='MATERIAL'
            area.spaces.active.shading.light='FLAT'
            area.spaces.active.shading.show_shadows=False
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.region_3d.view_camera_zoom=20
            area.spaces.active.clip_end=4000
if bpy.context.window:bpy.context.window.scene=board
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Aurora_FloodSafe.blend'),compress=True)
(OUT/'scenario_results.json').write_text(json.dumps([s['metrics'] for s in stages],indent=2))
import csv
with (OUT/'scenario_results.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(stages[0]['metrics']))
    writer.writeheader()
    writer.writerows(s['metrics'] for s in stages)
print('FLOODSAFE saved',len(board.objects),'command objects',len(world.objects),'city objects',flush=True)

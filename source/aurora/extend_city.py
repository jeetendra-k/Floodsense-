"""AURORA DISTRICT - GPL-3.0-or-later extension to Procgen Maps.

Build a graph-routed transit network and renewable district on the upstream
city. All geometry, animation, materials, and cameras are editable in Blender.
"""
import sys
from pathlib import Path
import math
import heapq
import random
import json
import bpy
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_base import configure, SEED, ROOT, procgen_maps, presets, city, operators

OUT = Path(sys.argv[sys.argv.index('--') + 1]) if '--' in sys.argv else ROOT
OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(SEED)
scene = bpy.context.scene
configure()
if not hasattr(scene, 'procgen_maps'):
    procgen_maps.register()
preset = presets.get_preset('METROPOLE')
terrain_params = operators._get_terrain_params(scene)
from procgen_maps.generators.terrain import sample_world_height
plan = city.plan_city(preset, terrain_params, SEED)

def ground(x, y):
    return sample_world_height(x, y, terrain_params)

def collection(name, parent=None):
    col = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(col)
    return col

root = collection('AURORA • New environment systems')
rail_col = collection('01 • Elevated maglev and stations', root)
train_col = collection('02 • Animated transit vehicles', root)
solar_col = collection('03 • Solar roofs', root)
hub_col = collection('04 • Helios renewable energy campus', root)
wind_col = collection('05 • Wind turbines', root)
camera_col = collection('06 • Cinematic & immersive cameras', root)

def material(name, color, metallic=0, roughness=.5, emission=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Metallic'].default_value = metallic
    p.inputs['Roughness'].default_value = roughness
    p.inputs['Emission Color'].default_value = (*color, 1)
    p.inputs['Emission Strength'].default_value = emission
    return m

concrete = material('Aurora / Warm ceramic concrete', (.28,.37,.40), .12, .65)
ivory = material('Aurora / Pearl composite', (.68,.83,.84), .32, .3)
metal = material('Aurora / Dark titanium', (.025,.07,.09), .72, .29)
solar = material('Aurora / Photovoltaic navy', (.012,.065,.16), .72,.22)
glass = material('Aurora / Turquoise reflective glazing', (.015,.28,.33), .68,.22)
teal = material('Aurora / Cyan guidance', (.016,.80,.72), .2,.25, 2.8)
amber = material('Aurora / Warm signal', (1,.27,.035), .15,.3, 2.2)
green = material('Aurora / Roof gardens', (.17,.41,.19),0,.78)
white = material('Aurora / Typographic white', (.78,.93,.94),.02,.4, .25)

# Efficient mesh construction for thousands of repeated components.
class Batch:
    def __init__(self, name, mat, col):
        self.name, self.mat, self.col = name, mat, col
        self.verts, self.faces = [], []
    def box(self, center, size, angle=0):
        a = len(self.verts)
        cx,cy,cz = center; sx,sy,sz = [s/2 for s in size]
        c,s = math.cos(angle), math.sin(angle)
        for x,y,z in [(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),
                      (-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)]:
            self.verts.append((cx+c*x-s*y,cy+s*x+c*y,cz+z))
        self.faces.extend(tuple(a+i for i in f) for f in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    def finish(self, parent=None):
        if not self.verts: return None
        mesh=bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.update()
        obj=bpy.data.objects.new(self.name,mesh)
        self.col.objects.link(obj)
        mesh.materials.append(self.mat)
        if parent: obj.parent=parent
        return obj

def move_to(obj,col):
    for old in list(obj.users_collection): old.objects.unlink(obj)
    col.objects.link(obj)
    return obj

def cylinder(name, loc, r, depth, mat, col, vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=r, depth=depth, location=loc)
    obj=move_to(bpy.context.object,col); obj.name=name; obj.data.materials.append(mat)
    for p in obj.data.polygons: p.use_smooth = len(p.vertices)==4
    return obj

def box(name, loc, size, mat, col, angle=0, parent=None, bevel=0):
    b=Batch(name,mat,col); b.box(loc,size,angle); obj=b.finish(parent)
    if bevel:
        mod=obj.modifiers.new('Edge bevel','BEVEL'); mod.width=bevel; mod.segments=2
        obj.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return obj

def tube(name, pts, radius, mat, col, cyclic=False):
    data=bpy.data.curves.new(name,'CURVE'); data.dimensions='3D'
    data.bevel_depth=radius; data.bevel_resolution=2; data.resolution_u=1
    spline=data.splines.new('POLY'); spline.points.add(len(pts)-1)
    for p,co in zip(spline.points,pts): p.co=(*co,1)
    spline.use_cyclic_u=cyclic
    ob=bpy.data.objects.new(name,data); col.objects.link(ob); data.materials.append(mat)
    return ob

def ring(name, center, r, thickness, mat, col):
    x,y,z=center
    return tube(name, [(x+r*math.cos(i*math.tau/96),y+r*math.sin(i*math.tau/96),z) for i in range(96)],thickness,mat,col,True)

def text(name, message, loc, size, mat, col, rotation=(0,0,0)):
    d=bpy.data.curves.new(name,'FONT'); d.body=message; d.align_x='CENTER'; d.size=size; d.extrude=.025
    ob=bpy.data.objects.new(name,d); col.objects.link(ob); ob.location=loc; ob.rotation_euler=rotation; d.materials.append(mat)
    return ob

# Reuse the upstream road graph. Select endpoints near the central east-west
# corridor, then Dijkstra prefers arterial roads and avoids the outer countryside.
graph=plan.street_graph
nodes=graph.nodes
adj={i:[] for i in range(len(nodes))}
for a,b,kind in graph.edges:
    if kind=='country': continue
    length=math.dist(nodes[a],nodes[b])
    midpoint_y=(nodes[a][1]+nodes[b][1])/2
    cost=length*(1 if kind=='arterial' else 1.35)*(1+abs(midpoint_y)/900)
    adj[a].append((b,cost)); adj[b].append((a,cost))
def closest(target): return min((i for i in adj if adj[i]),key=lambda i: math.dist(nodes[i],target))
start,end=closest((-255,-35)),closest((255,-35))
def route(a,b):
    heap=[(0,a)]; dist={a:0}; prev={}
    while heap:
        d,u=heapq.heappop(heap)
        if d!=dist[u]:continue
        if u==b:break
        for v,w in adj[u]:
            new=d+w
            if new<dist.get(v,math.inf):
                dist[v]=new; prev[v]=u; heapq.heappush(heap,(new,v))
    if b not in dist: raise RuntimeError('No connected transit route')
    path=[b]
    while path[-1]!=a:path.append(prev[path[-1]])
    return [Vector((*nodes[i],0)) for i in reversed(path)]
raw=route(start,end)
# Smooth right-angle transitions inside street intersections with short quadratic arcs.
def rounded(points, radius=3.0):
    result=[points[0]]
    for i in range(1,len(points)-1):
        a,b,c=points[i-1:i+2]
        vin=(b-a).normalized(); vout=(c-b).normalized()
        if vin.dot(vout)>.995:
            result.append(b);continue
        r=min(radius,(b-a).length*.25,(c-b).length*.25)
        p=b-vin*r; q=b+vout*r
        result.append(p)
        for j in range(1,9):
            t=j/8; result.append((1-t)**2*p+2*(1-t)*t*b+t*t*q)
    result.append(points[-1]);return result
path=rounded(raw)
lengths=[0.]
for a,b in zip(path,path[1:]):lengths.append(lengths[-1]+(b-a).length)
total=lengths[-1]
# Fixed level above the highest terrain sample yields an uninterrupted, graded guideway.
rail_z=max(ground(p.x,p.y) for p in path)+14
def at(distance, offset=0):
    distance=max(0,min(total,distance))
    for i in range(1,len(path)):
        if distance<=lengths[i] or i==len(path)-1:
            a,b=path[i-1],path[i]; tangent=(b-a).normalized()
            t=(distance-lengths[i-1])/max(.0001,lengths[i]-lengths[i-1])
            p=a.lerp(b,t); n=Vector((-tangent.y,tangent.x,0))
            p+=n*offset; p.z=rail_z
            return p,tangent,n
    raise RuntimeError('Empty route')
def ribbon(name, halfwidth, zoff, mat, offset=0):
    verts=[];faces=[]
    for i,p in enumerate(path):
        prev=path[max(0,i-1)]; nxt=path[min(len(path)-1,i+1)]
        t=(nxt-prev).normalized(); n=Vector((-t.y,t.x,0))
        for side in (-1,1):
            pos=p+n*(offset+side*halfwidth); verts.append((pos.x,pos.y,rail_z+zoff))
    for i in range(len(path)-1):
        a=i*2;faces.append((a,a+2,a+3,a+1))
    if zoff==0:
        base=len(verts);verts += [(x,y,z-1.4) for x,y,z in verts]
        for i in range(len(path)-1):
            a=i*2; faces.extend([(a,a+2,a+2+base,a+base),(a+1,a+1+base,a+3+base,a+3)])
        faces.extend([(0,base,base+1,1),(len(path)*2-2,len(path)*2-1,base*2-1,base*2-2)])
    data=bpy.data.meshes.new(name);data.from_pydata(verts,[],faces);data.update()
    obj=bpy.data.objects.new(name,data);rail_col.objects.link(obj);data.materials.append(mat)
    return obj
ribbon('Continuous elevated deck',3.9,0,concrete)
ribbon('Dark track A',1.45,.08,metal,-1.85);ribbon('Dark track B',1.45,.08,metal,1.85)
ribbon('Cyan line / west rail',.13,.13,teal,-3.65);ribbon('Cyan line / east rail',.13,.13,teal,3.65)
columns=Batch('Reinforced concrete pier assembly',concrete,rail_col)
footings=Batch('Pier caps and foundations',metal,rail_col)
for d in range(12,int(total)-6,24):
    p,t,n=at(d)
    # Preserve clear river navigation by omitting columns in the water corridor.
    if plan.river and plan.river.contains(p.x,p.y,2):continue
    g=ground(p.x,p.y)-.55
    columns.box((p.x,p.y,(g+rail_z-1.2)/2),(2.3,2.3,rail_z-1.2-g))
    footings.box((p.x,p.y,g+.6),(4,4,1.2))
    angle=math.atan2(t.y,t.x)
    footings.box((p.x,p.y,rail_z-1.1),(2.7,7.2,.95),angle)
columns.finish();footings.finish()
# Stations on long, straight route segments, separated along the line.
stations=[]
for idx,(a,b) in enumerate(zip(raw,raw[1:])):
    length=(b-a).length
    center=(a+b)/2
    if length>=28 and abs(center.x)<250 and (not plan.river or not plan.river.contains(center.x,center.y,8)):
        if not stations or all((center-s[0]).length>95 for s in stations):
            stations.append((center,(b-a).normalized()))
if len(stations)<2:
    stations=[at(total*f)[:2] for f in (.2,.55,.8)]
for i,(p,t) in enumerate(stations[:4]):
    angle=math.atan2(t.y,t.x);p.z=rail_z
    n=Vector((-t.y,t.x,0));name=['WEST GATE','RIVER LINK','CENTRAL','EAST GATE'][i]
    box('Station '+name+' platform',(p.x,p.y,rail_z+.25),(25,9.9,.45),concrete,rail_col,angle)
    for side in (-1,1):
        canopy=p+n*side*4.2
        box('Solar canopy '+name,(canopy.x,canopy.y,rail_z+4.8),(23,2.7,.32),solar,rail_col,angle)
        box('Station wayfinding '+name,(canopy.x,canopy.y,rail_z+3.75),(22,.22,.22),teal,rail_col,angle)
        for off in (-9,0,9):
            q=canopy+t*off
            box('Shelter support',(q.x,q.y,rail_z+2.5),(.46,.46,4.3),ivory,rail_col,angle)
    text('Station label '+name,name,(p.x,p.y,rail_z+5.05),1.4,white,rail_col,(0,0,angle))

def empty(name,col,location=(0,0,0)):
    ob=bpy.data.objects.new(name,None);col.objects.link(ob);ob.location=location;ob.empty_display_size=1
    return ob

def train(name,offset,reverse=False):
    system=empty(name,train_col)
    # Each car follows the arc independently, including through bends.
    for i in range(3):
        car=empty(name+' / articulated car '+str(i+1),train_col)
        car.parent=system
        box(name+' shell '+str(i),(0,0,1.65),(7.2,2.60,2.45),ivory,train_col,parent=car,bevel=.36)
        box(name+' glazing '+str(i),(0,0,2.09),(6.65,2.68,1.0),glass,train_col,parent=car,bevel=.22)
        box(name+' lower stripe '+str(i),(0,0,.75),(6.9,2.65,.15),teal,train_col,parent=car,bevel=.04)
        box(name+' bogie '+str(i),(0,0,.45),(5,1.75,.65),metal,train_col,parent=car)
        for window in (-2.3,0,2.3):
            box(name+' window rib',(window,0,2.10),(.10,2.70,1.15),ivory,train_col,parent=car)
        if i in (0,2):
            sign=-1 if i==0 else 1
            box(name+' headlights',(sign*3.61,0,1.25),(.12,2,.2),amber,train_col,parent=car,bevel=.04)
        prev_angle=None
        for frame in range(1,361):
            progress=(frame-1)/359
            central=13+(total-26)*(1-progress if reverse else progress)
            d=central+(i-1)*7.6*(-1 if reverse else 1)
            p,t,n=at(d,offset)
            back=at(d-2.5,offset)[0];front=at(d+2.5,offset)[0]
            direction=(front-back).normalized()
            angle=math.atan2(direction.y,direction.x)+(math.pi if reverse else 0)
            if prev_angle is not None:
                while angle-prev_angle>math.pi:angle-=math.tau
                while angle-prev_angle<-math.pi:angle+=math.tau
            prev_angle=angle
            car.location=(p.x,p.y,rail_z+.15);car.rotation_euler.z=angle
            car.keyframe_insert('location',frame=frame);car.keyframe_insert('rotation_euler',frame=frame)
        for fc in car.animation_data.action.fcurves:
            for k in fc.keyframe_points:k.interpolation='LINEAR'
    return system
train('AURORA Express 01',-1.85,False)
train('AURORA Express 02',1.85,True)

# Use each upstream building's footprint and facade roof type to locate solar
# installations, keeping center and corners clear of existing rooftop equipment.
panels=Batch('Photovoltaic cell arrays',solar,solar_col)
supports=Batch('Panel rails',metal,solar_col)
grids=Batch('Solar cell conductive seams',ivory,solar_col)
garden=Batch('Rooftop planted terraces',green,solar_col)
solar_buildings=0; cell_count=0
for bp in plan.building_plans:
    if bp.facade.roof_style!='flat' or bp.floors<4:continue
    xs=[p[0] for p in bp.footprint];ys=[p[1] for p in bp.footprint]
    w=max(xs)-min(xs);h=max(ys)-min(ys)
    if w<13 or h<13 or rng.random()>.65:continue
    cx=(max(xs)+min(xs))/2;cy=(max(ys)+min(ys))/2
    if math.hypot(cx,cy)>preset.radius:continue
    roof=ground(cx,cy)+bp.floors*bp.floor_height+.25
    for side in (-1,1):
        for x in (cx-w*.24,cx+w*.24):
            y=cy+side*h*.25
            panels.box((x,y,roof+.35),(min(w*.25,6),min(h*.23,5),.22))
            supports.box((x,y,roof+.12),(min(w*.22,5.5),.25,.3))
            for j in (-1,0,1):
                grids.box((x+j*min(w*.07,1.6),y,roof+.47),(.035,min(h*.23,5),.035))
            cell_count+=1
    garden.box((cx,cy+h*.33,roof+.04),(w*.43,1.3,.16))
    solar_buildings+=1
for batch in (panels,supports,grids,garden):batch.finish()

# Helios campus, located outside the upstream urban boundary on open terrain.
# Its circular pad is built at the maximum local terrain height, with vegetation
# inside the campus footprint hidden to avoid geometry clipping.
hub_x,hub_y=-230,-278
hub_r=49
hub_z=max(ground(hub_x+math.cos(a*math.tau/24)*hub_r,hub_y+math.sin(a*math.tau/24)*hub_r) for a in range(24))+1.4
for obj in bpy.data.objects:
    if obj.type=='EMPTY' and obj.instance_type=='COLLECTION' and math.hypot(obj.location.x-hub_x,obj.location.y-hub_y)<hub_r+2:
        obj.hide_render=True;obj.hide_set(True)
cylinder('Helios foundation', (hub_x,hub_y,hub_z-2.5),hub_r,5,concrete,hub_col,96)
cylinder('Microgrid courtyard',(hub_x,hub_y,hub_z+.1),45,.4,metal,hub_col,96)
ring('Courtyard cyan perimeter',(hub_x,hub_y,hub_z+.45),44,.16,teal,hub_col)
ring('Inner civic promenade',(hub_x,hub_y,hub_z+.45),17,.22,amber,hub_col)
cylinder('Energy tower plinth',(hub_x,hub_y,hub_z+1),10,2,ivory,hub_col)
cylinder('Hydrogen storage core',(hub_x,hub_y,hub_z+13.5),5.5,25,glass,hub_col)
for z in (3.5,8.5,13.5,18.5,23.5):
    ring('Tower structural band',(hub_x,hub_y,hub_z+z),5.65,.32,ivory,hub_col)
cylinder('Energy observation deck',(hub_x,hub_y,hub_z+25),8.5,1.15,ivory,hub_col)
ring('Energy beacon',(hub_x,hub_y,hub_z+26),8.1,.28,teal,hub_col)
cylinder('Beacon mast',(hub_x,hub_y,hub_z+31),.55,12,metal,hub_col,24)
ring('Antenna crown',(hub_x,hub_y,hub_z+36),2.5,.2,amber,hub_col)
canopy=Batch('Helios radial photovoltaic canopy',solar,hub_col)
canopy_frame=Batch('Radial canopy steel frames',ivory,hub_col)
pods=Batch('Battery storage modules',glass,hub_col)
for i in range(12):
    angle=i*math.tau/12
    x=hub_x+math.cos(angle)*32
    y=hub_y+math.sin(angle)*32
    canopy_frame.box((x,y,hub_z+2.4),(1.0,1.0,4.8),angle)
    canopy_frame.box((x,y,hub_z+5),(11.5,7.6,.3),angle)
    for j in (-2.5,2.5):
        u=x+j*math.cos(angle);v=y+j*math.sin(angle)
        canopy.box((u,v,hub_z+5.25),(4.7,7.1,.24),angle)
    x=hub_x+math.cos(angle)*22;y=hub_y+math.sin(angle)*22
    pods.box((x,y,hub_z+1),(5.5,3.0,1.95),angle+math.pi/2)
    tube('Radial energy conduit',[(hub_x+math.cos(angle)*r,hub_y+math.sin(angle)*r,hub_z+.40) for r in (8,17,22,32,42)],.10,teal,hub_col)
for batch in (canopy,canopy_frame,pods):batch.finish()
text('Helios campus title','HELIOS  /  AURORA',(hub_x,hub_y-39,hub_z+.50),3.2,white,hub_col)
text('Helios campus subtitle','RENEWABLE ENERGY CAMPUS',(hub_x,hub_y-35,hub_z+.51),1.4,white,hub_col)

# Wind farm: animated rotors reuse the same geometry, three blades per turbine.
for i,(x,y) in enumerate([(-130,-386),(-45,-398),(44,-405),(132,-400),(218,-378)]):
    z=ground(x,y); height=35+2*(i%2)
    cylinder('Wind turbine '+str(i+1)+' tower',(x,y,z+height/2),1.28,height,ivory,wind_col,28)
    cylinder('Wind turbine footing',(x,y,z+.35),3.5,.7,concrete,wind_col,32)
    box('Turbine nacelle',(x,y,z+height),(3.8,2.4,2.3),ivory,wind_col,bevel=.45)
    rotor=empty('Wind turbine '+str(i+1)+' animated rotor',wind_col,(x,y-1.9,z+height))
    for j in range(3):
        a=j*math.tau/3
        length=14
        # Tapered blade in local X-Z rotor plane.
        verts=[]
        for r,half in [(1.15,.58),(4,.92),(10,.48),(length,.13)]:
            for sign in (-1,1):
                vx=sign*half;vz=r
                verts.append((vx*math.cos(a)-vz*math.sin(a),0,vx*math.sin(a)+vz*math.cos(a)))
        m=bpy.data.meshes.new('Tapered turbine blade')
        m.from_pydata(verts,[],[(0,1,3,2),(2,3,5,4),(4,5,7,6)]);m.update()
        ob=bpy.data.objects.new('Aerodynamic blade',m);wind_col.objects.link(ob);ob.parent=rotor;m.materials.append(ivory)
        solid=ob.modifiers.new('Blade skin','SOLIDIFY');solid.thickness=.25
    rotor.rotation_euler.y=i*.8;rotor.keyframe_insert('rotation_euler',frame=1)
    rotor.rotation_euler.y=i*.8+math.tau*5;rotor.keyframe_insert('rotation_euler',frame=361)
    for fc in rotor.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'

# Cameras for a cinematic overview, transit detail, and stereoscopic-ready tour.
def camera(name,loc,target,lens=35):
    d=bpy.data.cameras.new(name);d.lens=lens;d.clip_end=3500;d.clip_start=.2
    d.stereo.interocular_distance=.065;d.stereo.convergence_distance=25
    ob=bpy.data.objects.new(name,d);camera_col.objects.link(ob)
    ob.location=loc;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob
hero=camera('01 | Aerial city reveal',(-605,-735,510),(0,-42,16),39)
p,t,n=at(13+(total-26)*95/359,-1.85)
detail=camera('02 | Transit corridor',tuple(p-t*21+n*24+Vector((0,0,24))),tuple(p+t*10+Vector((0,0,2))),37)
campus=camera('03 | Helios energy campus',(hub_x-94,hub_y-117,hub_z+100),(hub_x,hub_y,hub_z+8),38)
tour=camera('04 | Immersive moving aerial tour',(-550,-650,420),(0,0,25),36)
for f,loc,target in [(1,(-550,-620,410),(0,-20,10)),(130,(-250,-470,210),(10,-5,23)),(240,(90,-330,140),(0,20,22)),(360,(480,-560,330),(0,0,20))]:
    tour.location=loc;tour.rotation_euler=(Vector(target)-tour.location).to_track_quat('-Z','Y').to_euler()
    tour.keyframe_insert('location',frame=f);tour.keyframe_insert('rotation_euler',frame=f)
scene.camera=hero
scene.frame_start=1;scene.frame_end=360;scene.render.fps=24
scene.timeline_markers.clear()
for n,f in [('Aerial overview',1),('Eastbound maglev',96),('Wind and solar campus',180),('City fly-through',300)]:scene.timeline_markers.new(n,frame=f)
scene.frame_set(96)
# Scene's camera remains the chosen overview, with alternate cameras available in Outliner.
scene['Project']='AURORA DISTRICT | Regenerative smart city'
scene['New systems']='Graph-routed elevated maglev, rooftop solar, animated wind farm, Helios energy campus, four camera perspectives'
scene['Transit route meters']=round(total,2)
scene['Solar rooftops']=solar_buildings
scene['Solar panel groups']=cell_count
scene['Wind turbines']=5
scene['Station count']=min(len(stations),4)
scene['Scene seed']=SEED
scene.unit_settings.system='METRIC'
scene.render.engine='CYCLES'
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.cycles.max_bounces=5
scene.cycles.diffuse_bounces=2
scene.cycles.glossy_bounces=2
scene.cycles.transmission_bounces=3
scene.render.resolution_x=1600;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.filepath='//Aurora_overview.png'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure-=0.35
# Optimize the scene opened in desktop Blender: show a clean solid-material camera preview.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.shading.type='SOLID'
            area.spaces.active.shading.color_type='MATERIAL'
            area.spaces.active.shading.light='STUDIO'
            area.spaces.active.clip_end=3500
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.region_3d.view_perspective='CAMERA'
bpy.ops.object.select_all(action='DESELECT')
stats={'base_buildings':len(plan.all_building_plans),'street_edges':len(graph.edges),'route_m':round(total,2),
       'route_nodes':len(raw),'stations':min(len(stations),4),'solar_rooftops':solar_buildings,'solar_groups':cell_count,
       'turbines':5,'trains':2,'scene_objects':len(scene.objects),'mesh_vertices':sum(len(o.data.vertices) for o in scene.objects if o.type=='MESH'),
       'animation_frames':360,'city_diameter_m':640,'terrain_width_m':terrain_params.world_size,
       'upstream_commit':scene['upstream_commit']}
(OUT/'scene_stats.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
print('AURORA STATS',json.dumps(stats),flush=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'AURORA_District.blend'),compress=True)

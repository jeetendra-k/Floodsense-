"""Continuous river-stage visualization and representative street evacuees.

GPL-3.0-or-later. The 2D scenario model remains unchanged. The 3D water surface
uses the source raster's per-cell activation thresholds and interpolates rise
on every animation frame. Vehicles and runners are visual samples of validated
scenario routes, not additional population assignments or a traffic simulation.
"""
from pathlib import Path
import sys
import math
import json
import random

import numpy as np
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent / 'aurora'))
from flood_solver import FloodGrid
from build_base import configure, procgen_maps, operators, presets, city, SEED
from procgen_maps.generators.terrain import sample_world_height

world = bpy.data.scenes['01 | Flood emergency / 3D city']
board = bpy.data.scenes['02 | FloodSafe / Incident command map']
if bpy.context.window:
    bpy.context.window.scene = world
configure()
if not hasattr(world, 'procgen_maps'):
    procgen_maps.register()
params = operators._get_terrain_params(world)
def height(x, y):
    return float(sample_world_height(x, y, params))

model = json.loads((ROOT / 'model.json').read_text())
data = np.load(ROOT / 'grid.npz')
grid = FloodGrid(data['axis'], data['elevation'], data['river_level'], data['activation'], 5.)
nodes = model['nodes']
stages = model['stages']
roads = stages[0]['edges']
OUT = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(38)

def stage_at(frame):
    return max(0., min(6., (frame - 1) / 60.))

def collection(name, parent):
    result = bpy.data.collections.new(name)
    parent.children.link(result)
    return result

root = collection('FLOODSAFE | Continuous simulation and evacuees', world.collection)
water_col = collection('01 | Progressive water and road closures', root)
crowd_col = collection('02 | Pedestrian cohorts', root)
car_col = collection('03 | Evacuation vehicles', root)
camera_col = collection('04 | Street-level demonstration cameras', root)

# Hide old 3D flood surfaces/road strips. Keep the map and its statistics unchanged.
# Removing the redundant city-only geometry prevents overlapping surfaces.
for i, scenario in enumerate(stages):
    old = bpy.data.collections[f'Scenario {i+1} | +{scenario["stage"]:.0f} m | city']
    for obj in list(old.objects):
        if obj.name.startswith(('3D river-connected flood surface', 'Closure marking in 3D', 'Evacuation route in 3D')):
            bpy.data.objects.remove(obj, do_unlink=True)

def sample_cell(x,y):
    ix=round((x-grid.axis[0])/grid.step); iy=round((y-grid.axis[0])/grid.step)
    if not 0<=ix<len(grid.axis) or not 0<=iy<len(grid.axis):
        return math.inf, -1000.
    return float(grid.activation[iy,ix]),float(grid.river_level[iy])

def road_depth(x,y,stage):
    activation,ref=sample_cell(x,y)
    return max(0.,ref+stage-height(x,y)-.05) if activation <= stage else 0.

def point_close_stage(x,y):
    activation,ref=sample_cell(x,y)
    return max(activation, height(x,y)+.05+.25-ref)

def edge_close_stage(edge):
    a,b=nodes[edge['a']],nodes[edge['b']]
    count=max(2,math.ceil(edge['length']/2.5)+1)
    return min(point_close_stage(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
               for t in np.linspace(0,1,count))
thresholds={key:edge_close_stage(edge) for key,edge in roads.items()}
# Reconcile the continuous thresholds with the four independent model snapshots.
for scenario in stages:
    for key,e in scenario['edges'].items():
        assert (thresholds[key] <= scenario['stage']+1e-8) == e['closed'], (key,scenario['stage'])

class Geometry:
    def __init__(self):
        self.vertices=[];self.faces=[];self.face_attrs={};self.point_attrs={}
    def quad(self,vertices,face_values=None,point_values=None):
        index=len(self.vertices);self.vertices.extend(vertices)
        self.faces.append((index,index+1,index+2,index+3))
        for key,value in (face_values or {}).items():self.face_attrs.setdefault(key,[]).append(value)
        for key,values in (point_values or {}).items():self.point_attrs.setdefault(key,[]).extend(values)
    def create(self,name,col,mat=None):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices,[],self.faces);mesh.update()
        for domain,attrs in [('FACE',self.face_attrs),('POINT',self.point_attrs)]:
            for name_, values in attrs.items():
                att=mesh.attributes.new(name_,'FLOAT',domain)
                att.data.foreach_set('value', np.asarray(values,dtype=np.float32))
        obj=bpy.data.objects.new(name,mesh);col.objects.link(obj)
        if mat:mesh.materials.append(mat)
        return obj

def node_tree(name):
    group=bpy.data.node_groups.new(name,'GeometryNodeTree')
    group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    n=group.nodes;links=group.links
    inp=n.new('NodeGroupInput');out=n.new('NodeGroupOutput')
    time=n.new('GeometryNodeInputSceneTime')
    def math_node(operation,a,b=None):
        node=n.new('ShaderNodeMath');node.operation=operation
        for i,val in enumerate((a,b)):
            if val is None:continue
            if isinstance(val,(float,int)):node.inputs[i].default_value=val
            else:links.new(val,node.inputs[i])
        return node.outputs[0]
    def attr(name_):
        node=n.new('GeometryNodeInputNamedAttribute');node.data_type='FLOAT'
        node.inputs['Name'].default_value=name_
        return node.outputs['Attribute']
    stage=math_node('MINIMUM',math_node('MAXIMUM',math_node('DIVIDE',math_node('SUBTRACT',time.outputs['Frame'],1),60),0),6)
    def delete(geo,select):
        node=n.new('GeometryNodeDeleteGeometry');node.domain='FACE'
        links.new(geo,node.inputs['Geometry']);links.new(select,node.inputs['Selection'])
        return node.outputs['Geometry']
    def move_z(geo,z):
        combine=n.new('ShaderNodeCombineXYZ');links.new(z,combine.inputs['Z'])
        node=n.new('GeometryNodeSetPosition')
        links.new(geo,node.inputs['Geometry']);links.new(combine.outputs['Vector'],node.inputs['Offset'])
        return node.outputs['Geometry']
    def set_material(geo,material,select=None):
        node=n.new('GeometryNodeSetMaterial');node.inputs['Material'].default_value=material
        links.new(geo,node.inputs['Geometry'])
        if select is not None:links.new(select,node.inputs['Selection'])
        return node.outputs['Geometry']
    return group,inp,out,stage,math_node,attr,delete,move_z,set_material

def modifier(obj,group):
    m=obj.modifiers.new(group.name,'NODES');m.node_group=group

# A single mesh gives each water cell a FACE-domain activation threshold and a
# local ground-to-reference difference. Geometry Nodes evaluates rise from the
# scene frame and grows newly connected cells over a short 0.24 m transition.
# The calculated threshold remains the earliest possible connection. Within
# each two-metre interval, a distance-based visual arrival lag propagates the
# newly connected cells outward from the river, without delaying any cell past
# its next exact scenario anchor. This is visual interpolation, not a flow-rate
# or flood arrival-time prediction.
river=city.plan_city(presets.get_preset('METROPOLE'),params,SEED).river
river_points=sorted(river.points,key=lambda p:p[1])
river_x=np.interp(grid.axis,[p[1] for p in river_points],[p[0] for p in river_points])
water=Geometry()
for j,y in enumerate(grid.axis):
    for k,x in enumerate(grid.axis):
        local=float(grid.elevation[j,k]-grid.river_level[j])
        threshold=max(float(grid.activation[j,k]),local+.05)
        if threshold>6:continue
        anchor=2*math.ceil(max(0.,threshold)/2)
        lag=.58*min(1.,abs(x-river_x[j])/180.)
        visual_threshold=max(threshold,min(threshold+lag,anchor-.035))
        growth_span=max(.035,min(.24,anchor-visual_threshold))
        half=grid.step/2
        lo=float(np.interp(y-half,grid.axis,grid.river_level))+.035
        hi=float(np.interp(y+half,grid.axis,grid.river_level))+.035
        water.quad([(x-half,y-half,lo),(x+half,y-half,lo),(x+half,y+half,hi),(x-half,y+half,hi)],
                   {'wet_threshold':visual_threshold,'local_height':local, 'growth_span':growth_span})
water_obj=water.create('Progressive inundation surface | 5m river-connected cells',water_col)
materials=[bpy.data.materials[name] for name in ('FS | Shallow visible flood','FS | Flood water','FS | Deep inundation')]
for mat in materials:
    p=mat.node_tree.nodes.get('Principled BSDF')
    p.inputs['Roughness'].default_value=.17
    p.inputs['Metallic'].default_value=.1
    texture=mat.node_tree.nodes.new('ShaderNodeTexNoise');texture.noise_dimensions='4D'
    texture.inputs['Scale'].default_value=.38;texture.inputs['Detail'].default_value=2.3
    texture.inputs['Roughness'].default_value=.55
    driver=texture.inputs['W'].driver_add('default_value').driver;driver.expression='frame / 65.0'
    coords=mat.node_tree.nodes.new('ShaderNodeTexCoord')
    bump=mat.node_tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.25;bump.inputs['Distance'].default_value=.10
    mat.node_tree.links.new(coords.outputs['Object'],texture.inputs['Vector'])
    mat.node_tree.links.new(texture.outputs['Fac'],bump.inputs['Height'])
    mat.node_tree.links.new(bump.outputs['Normal'],p.inputs['Normal'])
group,inp,out,stage,math_n,attr,delete,move_z,set_material=node_tree('FloodSense | Continuous water surface')
links=group.links
threshold=attr('wet_threshold')
geo=delete(inp.outputs['Geometry'],math_n('LESS_THAN',stage,threshold))
growth=math_n('MINIMUM',math_n('MAXIMUM',math_n('DIVIDE',math_n('SUBTRACT',stage,threshold),attr('growth_span')),.001),1.)
scale=group.nodes.new('GeometryNodeScaleElements');scale.domain='FACE';scale.scale_mode='UNIFORM'
links.new(geo,scale.inputs['Geometry']);links.new(growth,scale.inputs['Scale'])
pos=group.nodes.new('GeometryNodeInputPosition')
links.new(pos.outputs['Position'],scale.inputs['Center'])
geo=move_z(scale.outputs['Geometry'],stage)
depth=math_n('SUBTRACT',stage,attr('local_height'))
geo=set_material(geo,materials[0]);geo=set_material(geo,materials[1],math_n('GREATER_THAN',depth,.5))
geo=set_material(geo,materials[2],math_n('GREATER_THAN',depth,2.))
links.new(geo,out.inputs['Geometry']);modifier(water_obj,group)
water_obj['Flood stage']='0–6 m continuously over frames 1–361, held until frame 480'
water_obj['Cell count']=len(water.faces)

# Gradual road closure overlay using the same threshold as the routing model.
def ribbon_segment(geometry,p,q,width,threshold,lift=.33):
    dx=q[0]-p[0];dy=q[1]-p[1];length=math.hypot(dx,dy)
    if length<.0001:return
    nx,ny=-dy/length*width/2,dx/length*width/2
    xy=[(p[0]-nx,p[1]-ny),(q[0]-nx,q[1]-ny),(q[0]+nx,q[1]+ny),(p[0]+nx,p[1]+ny)]
    verts=[];activation=[];offset=[]
    for x,y in xy:
        h=height(x,y)+lift;act,ref=sample_cell(x,y)
        verts.append((x,y,h));activation.append(min(act,1000));offset.append(ref+lift-h)
    geometry.quad(verts,{'closure_stage':threshold},{'wet_activation':activation,'water_offset':offset})

def edge_ribbons(geometry,edge,width,threshold,lift=.33):
    p,q=nodes[edge['a']],nodes[edge['b']]
    count=max(2,math.ceil(edge['length']/5)+1)
    pts=[(p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t) for t in np.linspace(0,1,count)]
    for a,b in zip(pts,pts[1:]):ribbon_segment(geometry,a,b,width,threshold,lift)

closed=Geometry()
for key,edge in roads.items():
    if thresholds[key]<=6:edge_ribbons(closed,edge,1.85,thresholds[key])
closed_obj=closed.create('Progressive closure markings',water_col,bpy.data.materials['FS | Hazard red'])
group,inp,out,stage,math_n,attr,delete,move_z,set_material=node_tree('FloodSense | Continuous road closure')
geo=delete(inp.outputs['Geometry'],math_n('LESS_THAN',stage,attr('closure_stage')))
rise=math_n('MAXIMUM',0,math_n('ADD',stage,attr('water_offset')))
wet=math_n('GREATER_THAN',stage,attr('wet_activation'))
geo=move_z(geo,math_n('MULTIPLY',rise,wet))
group.links.new(geo,out.inputs['Geometry']);modifier(closed_obj,group)

# A green segment disappears as soon as every allocated path using the segment
# becomes invalid during interpolation. The 2D map continues to show the
# original four exact scenario snapshots.
def show_between(obj,start,end):
    keys={1: start==1,start:True,end:True}
    if start>1:keys[start-1]=False
    if end<480:keys[end+1]=False
    for f,visible in sorted(keys.items()):
        obj.hide_render=not visible;obj.hide_viewport=not visible
        obj.keyframe_insert('hide_render',frame=f);obj.keyframe_insert('hide_viewport',frame=f)

route_group,inp,out,stage,math_n,attr,delete,_,_=node_tree('FloodSense | Filter route by continuous closure')
geo=delete(inp.outputs['Geometry'],math_n('GREATER_THAN',stage,attr('closure_stage')))
route_group.links.new(geo,out.inputs['Geometry'])
for i,scenario in enumerate(stages):
    alive={}
    for a in scenario['allocation']:
        if not a['edges']:continue
        limit=min(thresholds[str(key)] for key in a['edges'])
        if not a.get('temporary'):
            x,y=nodes[a['shelter']];limit=min(limit,point_close_stage(x,y))
        for key in a['edges']:
            key=str(key);alive[key]=max(alive.get(key,-math.inf),limit)
    ribbons=Geometry()
    for key,limit in alive.items():
        edge_ribbons(ribbons,roads[key],.65,min(limit,1000),.10)
    if not ribbons.faces:continue
    ob=ribbons.create(f'Feasible route ribbons | stage {i+1}',water_col,bpy.data.materials['FS | Route green'])
    modifier(ob,route_group);show_between(ob,1+i*120,120+i*120)

# Lightweight shared meshes for pedestrians and vehicles.
def color(name,rgba,metallic=0,rough=.54):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgba,1.);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*rgba,1)
    p.inputs['Metallic'].default_value=metallic;p.inputs['Roughness'].default_value=rough
    return m
skin=[color('Evacuee skin '+str(i),c) for i,c in enumerate([(.32,.18,.11),(.63,.38,.22),(.79,.52,.35)])]
shirts=[color('Evacuee clothing '+str(i),c) for i,c in enumerate([(.85,.17,.05),(.06,.38,.72),(.12,.55,.23),(.75,.56,.12),(.48,.17,.54)])]
pants=color('Evacuee trousers',(.035,.06,.105))
shoes=color('Evacuee shoes',(.018,.022,.027))
hair=color('Evacuee hair',(.055,.03,.018))
car_colors=[color('Vehicle paint '+str(i),c,.42,.25) for i,c in enumerate([(.73,.12,.10),(.06,.29,.52),(.84,.8,.74),(.97,.64,.12),(.12,.42,.33)])]
window=color('Vehicle glazing',(.025,.075,.11),.52,.17)
rubber=color('Vehicle tires',(.018,.018,.019),0,.88)
lights=color('Vehicle headlamps',(.94,.94,.73),0,.22)
taillights=color('Vehicle rear lamps',(.85,.035,.028),.2,.3)
mesh_cache={}
def base_mesh(shape,mat):
    key=(shape,mat.name)
    if key in mesh_cache:return mesh_cache[key]
    b=bmesh.new()
    if shape=='sphere':
        bmesh.ops.create_uvsphere(b,u_segments=12,v_segments=8,radius=1)
    elif shape=='cylinder':
        bmesh.ops.create_cone(b,cap_ends=True,cap_tris=False,segments=16,radius1=1,radius2=1,depth=2)
    elif shape=='cube':
        bmesh.ops.create_cube(b,size=2)
        bmesh.ops.bevel(b,geom=list(b.edges),offset=.10,segments=2,affect='EDGES')
    mesh=bpy.data.meshes.new('Shared '+shape+' '+mat.name);b.to_mesh(mesh);b.free();mesh.materials.append(mat)
    if shape!='cube':
        for poly in mesh.polygons:poly.use_smooth=True
    mesh_cache[key]=mesh;return mesh

def empty(name,col,loc=(0,0,0),parent=None):
    obj=bpy.data.objects.new(name,None);col.objects.link(obj);obj.parent=parent;obj.location=loc;obj.empty_display_size=.12
    return obj

def part(name,shape,mat,col,parent,loc,scale,rotation=(0,0,0)):
    obj=bpy.data.objects.new(name,base_mesh(shape,mat));col.objects.link(obj);obj.parent=parent
    obj.location=loc;obj.scale=scale;obj.rotation_euler=rotation
    return obj

def descendants(root):
    result=[root]
    for c in root.children:result+=descendants(c)
    return result

def animate_visible(root,start,end):
    for o in descendants(root):show_between(o,start,end)

def cycle_rotation(obj,axis,values):
    for f,value in values:
        obj.rotation_euler[axis]=value;obj.keyframe_insert('rotation_euler',index=axis,frame=f)
    for fc in obj.animation_data.action.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='BEZIER'
        fc.modifiers.new('CYCLES')

def make_person(name,shirt,complexion,phase=0,scale=1.):
    person=empty(name,crowd_col);person.scale=(scale,)*3
    torso=empty(name+' body lean',crowd_col,(0,0,0),person);torso.rotation_euler.y=.12
    part(name+' torso','sphere',shirt,crowd_col,torso,(0,0,1.17),(.17,.23,.31))
    part(name+' pelvis','sphere',pants,crowd_col,person,(0,0,.91),(.17,.21,.15))
    part(name+' neck','sphere',complexion,crowd_col,torso,(0,0,1.49),(.075,.075,.10))
    part(name+' head','sphere',complexion,crowd_col,torso,(.015,0,1.65),(.115,.105,.14))
    part(name+' hair','sphere',hair,crowd_col,torso,(-.015,0,1.742),(.105,.10,.07))
    # Orange/red/blue/green figures have recognizable silhouettes and anatomical
    # pivots. Arms and knees have their own cycles.
    shift=1+phase
    for side,sgn in [('L',1),('R',-1)]:
        arm=empty(name+' shoulder '+side,crowd_col,(0,sgn*.22,1.42),torso)
        elbow=empty(name+' elbow '+side,crowd_col,(0,0,-.25),arm)
        part(name+' sleeve '+side,'sphere',shirt,crowd_col,arm,(0,0,-.12),(.069,.07,.16))
        part(name+' forearm '+side,'sphere',complexion,crowd_col,elbow,(0,0,-.116),(.048,.048,.13))
        part(name+' hand '+side,'sphere',complexion,crowd_col,elbow,(0,0,-.25),(.052,.045,.06))
        leg=empty(name+' hip '+side,crowd_col,(0,sgn*.105,.90),person)
        knee=empty(name+' knee '+side,crowd_col,(0,0,-.405),leg)
        part(name+' thigh '+side,'sphere',pants,crowd_col,leg,(0,0,-.20),(.075,.076,.23))
        part(name+' shin '+side,'sphere',pants,crowd_col,knee,(0,0,-.18),(.061,.057,.21))
        part(name+' shoe '+side,'sphere',shoes,crowd_col,knee,(.06,0,-.385),(.119,.068,.055))
        cycle_rotation(leg,1,[(shift,-sgn*.70),(shift+6,sgn*.70),(shift+12,-sgn*.70)])
        cycle_rotation(knee,1,[(shift, .45 if sgn>0 else .12),(shift+6,.12 if sgn>0 else .45),(shift+12,.45 if sgn>0 else .12)])
        cycle_rotation(arm,1,[(shift,sgn*.75),(shift+6,-sgn*.75),(shift+12,sgn*.75)])
        cycle_rotation(elbow,1,[(shift,-.95),(shift+6,-.55),(shift+12,-.95)])
    return person

def make_car(name,paint):
    root=empty(name,car_col)
    part(name+' lower body','cube',paint,car_col,root,(0,0,.59),(2.0,.84,.34))
    part(name+' cabin','cube',paint,car_col,root,(-.18,0,1.04),(1.13,.74,.28))
    part(name+' windshield','cube',window,car_col,root,(.82,0,1.16),(.14,.66,.20),(0,.25,0))
    part(name+' rear glass','cube',window,car_col,root,(-1.17,0,1.16),(.13,.66,.19),(0,-.25,0))
    for side in (-1,1):
        part(name+' side windows','cube',window,car_col,root,(-.16,side*.735,1.13),(.87,.028,.17))
        part(name+' headlight','cube',lights,car_col,root,(1.98,side*.53,.65),(.035,.21,.11))
        part(name+' tail lamp','cube',taillights,car_col,root,(-1.99,side*.53,.65),(.035,.21,.11))
        for x in (-1.24,1.24):
            wheel=part(name+' wheel','cylinder',rubber,car_col,root,(x,side*.84,.34),(.34,.34,.12),(math.pi/2,0,0))
            wheel.rotation_euler.z=0;wheel.keyframe_insert('rotation_euler',index=2,frame=1)
            wheel.rotation_euler.z=math.tau;wheel.keyframe_insert('rotation_euler',index=2,frame=13)
            for fc in wheel.animation_data.action.fcurves:
                for kp in fc.keyframe_points:kp.interpolation='LINEAR'
                fc.modifiers.new('CYCLES')
    return root

class Route:
    def __init__(self,coordinates):
        self.points=[Vector((x,y,0)) for x,y in coordinates]
        self.lengths=[0.]
        for a,b in zip(self.points,self.points[1:]):self.lengths.append(self.lengths[-1]+(b-a).length)
        self.length=self.lengths[-1]
    def at(self,d):
        d=max(0.,min(self.length,d))
        for i in range(1,len(self.points)):
            if d<=self.lengths[i] or i==len(self.points)-1:
                a,b=self.points[i-1:i+1]
                t=(d-self.lengths[i-1])/max(.0001,self.lengths[i]-self.lengths[i-1])
                forward=(b-a).normalized()
                return a.lerp(b,t),forward
        raise RuntimeError('Empty route')
    def pose(self,d,offset,stage):
        p,direction=self.at(d)
        n=Vector((-direction.y,direction.x,0))
        # Keep the route lane/side position only when the specified position remains
        # within the same simplified road-depth tolerance. Otherwise fall back
        # toward the validated centerline.
        for scale in (1.,.65,.3,0.):
            q=p+n*offset*scale
            if road_depth(q.x,q.y,stage)<.25:
                return q,direction
        return p,direction

audit=[]
trajectory_points=[]
def animate_route(obj,route,start,end,dist0,dist1,offset,kind):
    angle=None;max_depth=0.;poses={}
    for f in range(start,end+1,2):
        t=(f-start)/max(1,end-start)
        pos,direction=route.pose(dist0+(dist1-dist0)*t,offset,stage_at(f))
        actual=road_depth(pos.x,pos.y,stage_at(f));max_depth=max(max_depth,actual)
        yaw=math.atan2(direction.y,direction.x)
        if angle is not None:
            while yaw-angle>math.pi:yaw-=math.tau
            while yaw-angle<-math.pi:yaw+=math.tau
        angle=yaw
        bob=.025*math.sin(f*math.tau/12) if kind=='person' else 0
        pos.z=height(pos.x,pos.y)+.075+bob
        obj.location=pos;obj.rotation_euler.z=yaw
        obj.keyframe_insert('location',frame=f);obj.keyframe_insert('rotation_euler',index=2,frame=f)
        poses[f]=(pos.copy(),direction.copy())
        trajectory_points.append((pos.x,pos.y))
    for fc in obj.animation_data.action.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    animate_visible(obj,start,end)
    obj['Representative evacuee']=True;obj['Max sampled road depth']=max_depth
    obj['Playback first frame']=start;obj['Playback last frame']=end
    audit.append({'name':obj.name,'type':kind,'start':start,'end':end,'distance_m':round(dist1-dist0,2),'max_sampled_depth_m':round(max_depth,4)})
    assert max_depth<.25,(obj.name,max_depth)
    return poses

# Hero evacuation group on a street known to remain open through +6 m.
# These representative figures use a section of the route ending at shelter 87.
hero_route=Route([(16.5,-277),(16.5,-230),(16.5,-187)])
hero_people=[]
for i in range(8):
    person=make_person(f'Priority pedestrian {i+1:02d}',shirts[i%len(shirts)],skin[i%len(skin)],i*2, .94+rng.random()*.10)
    d0=1.8+i*1.65;d1=min(hero_route.length-1, d0+76)
    poses=animate_route(person,hero_route,1,480,d0,d1,4.12+(i%2)*.36,'person')
    hero_people.append((person,poses))
for i in range(4):
    start=22+i*85;end=min(480,start+250)
    car=make_car(f'Evacuation vehicle main {i+1}',car_colors[i%len(car_colors)])
    animate_route(car,hero_route,start,end,0.,min(hero_route.length-2,(end-start)/24*8.2),-1.65,'vehicle')

# Other city districts visibly evacuate along representative paths from the
# next scenario's reachable allocations, which are conservative throughout
# the continuous preceding interval. These are not new numerical assignments.
for i in range(4):
    chosen=stages[min(i+1,3)]['allocation']
    usable=[a for a in chosen if a['length']>=25 and len(a['nodes'])>1
            and all(thresholds[str(k)]>=(i+1)*2-1e-8 if i<3 else thresholds[str(k)]>6 for k in a['edges'])]
    if not usable:continue
    # Spread route starts across the urban graph.
    usable=sorted(usable,key=lambda a:(-a['people'],a['origin']))
    for j,a in enumerate(usable[:7]):
        route=Route([nodes[n] for n in a['nodes']])
        f0=1+i*120+3+j*3;f1=min(120+i*120,f0+104)
        span=min(route.length-2,(f1-f0)/24*3.5)
        if span>3:
            start_dist=min(max(0.,route.length-span-1),route.length*.18)
            person=make_person(f'Pedestrian district {i+1}-{j+1}',shirts[(i+j)%5],skin[(i+j)%3],j*3,.94+rng.random()*.12)
            animate_route(person,route,f0,f1,start_dist,start_dist+span,2.35 if j%2 else -2.35,'person')
        if j<3 and route.length>35:
            c0=f0+9;c1=min(120+i*120,c0+90)
            span=min(route.length-2,(c1-c0)/24*9.)
            if span>5:
                car=make_car(f'Evacuation vehicle district {i+1}-{j+1}',car_colors[(i+j)%5])
                animate_route(car,route,c0,c1,0.,span,-1.4,'vehicle')

# A second camera focuses on the northern flood edge. Edge 279 is an allocated
# +4 m route and remains open at that anchor, with inundation on its south side.
# The animation stops before the link's modeled closure.
border_route=Route([(186.5,265.0),(152.0,265.0)])
border_end=min(270,math.floor(thresholds['279']*60)-2)
for i in range(6):
    start=80+i*7
    person=make_person(f'Flood-edge pedestrian {i+1}',shirts[(i+2)%5],skin[i%3],i*2,.94+rng.random()*.12)
    d0=.8+i*1.4;d1=min(border_route.length-1.,d0+(border_end-start)/24*3.6)
    animate_route(person,border_route,start,border_end,d0,d1,-4.2-(i%2)*.3,'person')
for i in range(2):
    start=170+i*22;end=min(border_end,start+96)
    car=make_car(f'Flood-edge evacuation vehicle {i+1}',car_colors[(i+2)%5])
    animate_route(car,border_route,start,end,0.,min(border_route.length-1.,(end-start)/24*7.6),1.2,'vehicle')

# Remove only static parked-car instances whose footprints would intersect
# the animation lanes. The rest of the procedural street props are retained.
samples=np.asarray(trajectory_points)
cleared=0
for obj in world.objects:
    if obj.get('procgen_maps_asset_id')!='parked_car':continue
    delta=samples-np.array((obj.location.x,obj.location.y))
    if np.any(np.sum(delta*delta,axis=1)<3.0**2):
        obj.hide_render=True;obj.hide_viewport=True
        cleared+=1
# A linked street-level scene shows the same continuous water and evacuation
# geometry from a moving camera, without changing the original map.
camera_data=bpy.data.cameras.new('Evacuation follow camera');camera_data.lens=31;camera_data.clip_start=.12;camera_data.clip_end=3000
camera=bpy.data.objects.new('03 | Evacuee street-level tracking camera',camera_data);camera_col.objects.link(camera)
for f in range(1,481,4):
    # Follow the group from the roadside; the street corridor is open and
    # visible throughout the selected flood scenarios.
    d=10.0+(f-1)/479*76
    p,forward=hero_route.at(min(hero_route.length-2,d))
    # Lower side view puts animated figures and vehicles in the foreground.
    loc=p-forward*17 + Vector((1.0,0,0));loc.z=height(loc.x,loc.y)+5.2
    target=p+forward*3+Vector((-1.2,0,0));target.z=height(target.x,target.y)+1.4
    camera.location=loc;camera.rotation_euler=(target-loc).to_track_quat('-Z','Y').to_euler()
    camera.keyframe_insert('location',frame=f);camera.keyframe_insert('rotation_euler',frame=f)
for fc in camera.animation_data.action.fcurves:
    for kp in fc.keyframe_points:kp.interpolation='LINEAR'
street=world.copy()
street.name='03 | Street-level evacuation'
street.use_fake_user=True;board.use_fake_user=True;world.use_fake_user=True
street.camera=camera;street.frame_start=1;street.frame_end=480
street.render.filepath='//FloodSafe_Street_Evacuation.png'
street['Purpose']='Animated representative evacuation pedestrians and cars on model-feasible street segments.'
edge_camera_data=bpy.data.cameras.new('Flood-edge evacuation camera')
edge_camera_data.lens=36;edge_camera_data.clip_end=3000
edge_camera=bpy.data.objects.new('04 | Elevated flood edge camera',edge_camera_data)
camera_col.objects.link(edge_camera)
for f in range(1,481,8):
    # A stable view from the open northern side, slightly tracking the walkers.
    d=min(border_route.length-8,max(1,(f-85)/24*3.6))
    p,_=border_route.at(d)
    location=Vector((p.x+15,p.y+15,height(p.x,p.y)+10.8))
    target=Vector((p.x-3,p.y-5,height(p.x,p.y)+1.))
    edge_camera.location=location;edge_camera.rotation_euler=(target-location).to_track_quat('-Z','Y').to_euler()
    edge_camera.keyframe_insert('location',frame=f);edge_camera.keyframe_insert('rotation_euler',frame=f)
for fc in edge_camera.animation_data.action.fcurves:
    for kp in fc.keyframe_points:kp.interpolation='LINEAR'
edge_scene=world.copy();edge_scene.name='04 | Flood-edge evacuation'
edge_scene.use_fake_user=True;edge_scene.camera=edge_camera;edge_scene.frame_start=1;edge_scene.frame_end=480
edge_scene.render.filepath='//FloodSafe_Flood_Edge.png'
edge_scene['Purpose']='View of a model-feasible evacuation street adjacent to rising inundation.'
world['Progressive flood']='Scene Time drives 0–6 m rise, distance-staggered cell expansion and continuous road closures. Timeline anchors preserve the four independent comparison cases.'
world['Representative moving pedestrians']=sum(a['type']=='person' for a in audit)
world['Representative moving vehicles']=sum(a['type']=='vehicle' for a in audit)
world['Evacuation visual scope']='Sample animated figures and cars, not the synthetic numerical population and not a traffic simulation.'
# Check water evaluates continuously at non-stage-boundary frames.
if bpy.context.window:bpy.context.window.scene=world
counts=[]
for f in (1,31,61,91,121,151,181,211,241,271,301,331,361,401,480):
    world.frame_set(f)
    deps=bpy.context.evaluated_depsgraph_get()
    obj=water_obj.evaluated_get(deps);mesh=obj.to_mesh()
    counts.append({'frame':f,'rise_m':stage_at(f),'visible_faces':len(mesh.polygons)})
    obj.to_mesh_clear()
assert counts[0]['visible_faces']==0
assert all(a['visible_faces']<=b['visible_faces'] for a,b in zip(counts,counts[1:]))
assert len(set(x['visible_faces'] for x in counts[1:10]))>=6,counts
print('Progressive water:',counts,flush=True)
print('Representative moving participants:',len(audit),flush=True)
for sc in (world,street,edge_scene,board):
    sc.frame_set(241)
if bpy.context.window:bpy.context.window.scene=world
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Aurora_FloodSafe.blend'),compress=True)
(OUT/'animation_validation.json').write_text(json.dumps({'water_frames':counts,'agents':audit,'cleared_static_parked_cars':cleared,
    'road_depth_threshold_m':.25,'path_note':'Representative pedestrian/vehicle samples; depth checked at two-frame position keys.'},indent=2))

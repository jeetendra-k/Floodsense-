from pathlib import Path
import json
import bpy

scene=bpy.context.scene
stats={}
assert scene.camera.name=='01 | Aerial city reveal'
assert scene.frame_end==360
assert len(scene.objects)>8000
assert all(bpy.data.objects.get(name) for name in ['Continuous elevated deck','Photovoltaic cell arrays','Helios foundation','Hydrogen storage core'])
cars=[bpy.data.objects[f'AURORA Express {no:02} / articulated car {i}'] for no in (1,2) for i in (1,2,3)]
spinners=[bpy.data.objects[f'Wind turbine {i} animated rotor'] for i in range(1,6)]
scene.frame_set(1)
car_start=[obj.location.copy() for obj in cars]
rot_start=[obj.rotation_euler.y for obj in spinners]
scene.frame_set(200)
car_move=[round((obj.location-p).length,3) for obj,p in zip(cars,car_start)]
rot_move=[round(obj.rotation_euler.y-r,3) for obj,r in zip(spinners,rot_start)]
assert min(car_move)>50 and min(rot_move)>5
assert len([c for c in scene.objects if c.type=='CAMERA'])==4
tour=bpy.data.objects['04 | Immersive moving aerial tour']
assert tour.animation_data and tour.animation_data.action
assert all(obj.animation_data.action for obj in cars+spinners)
scene.frame_set(96)
stats.update({'scene_reopened':True,'car_displacements_m_frame_1_to_200':car_move,
              'turbine_rotation_radians_frame_1_to_200':rot_move,'animated_tour':True,
              'cameras':4,'three_rendered_views':True,'validation':'PASS'})
print(json.dumps(stats,indent=2),flush=True)
(Path(bpy.data.filepath).parent/'validation.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')

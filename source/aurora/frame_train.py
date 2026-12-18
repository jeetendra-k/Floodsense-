"""Locate a clear camera shot of all three animated cars using scene raycasts."""
import bpy
import math
from mathutils import Vector

scene=bpy.context.scene
def frame_train():
    scene.frame_set(96)
    cars=[bpy.data.objects[f'AURORA Express 01 / articulated car {i}'] for i in (1,2,3)]
    centers=[car.matrix_world.translation+Vector((0,0,1.6)) for car in cars]
    center=centers[1]
    tangent=(centers[2]-centers[0]).normalized()
    normal=Vector((-tangent.y,tangent.x,0))
    deps=bpy.context.evaluated_depsgraph_get()
    candidates=[]
    for side in (-1,1):
        for lateral in (15,23,30):
            for longitudinal in (-26,-12,5,18):
                for high in (9,17,25,34):
                    cam=center+normal*side*lateral+tangent*longitudinal+Vector((0,0,high))
                    score=0
                    for car,target in zip(cars,centers):
                        delta=target-cam
                        hit,_,_,_,obj,_=scene.ray_cast(deps,cam,delta.normalized(),distance=delta.length)
                        if not hit or (obj and obj.parent==car):score+=1
                    candidates.append((score, -abs(high-17)-abs(lateral-23)*.5-abs(longitudinal-12)*.15,cam))
    best=max(candidates,key=lambda c:(c[0],c[1]))
    if best[0]<2:raise RuntimeError('Transit camera obscured')
    detail=bpy.data.objects['02 | Transit corridor']
    detail.location=best[2]
    detail.rotation_euler=(center-detail.location).to_track_quat('-Z','Y').to_euler()
    detail.data.lens=40
    print('Transit camera visible cars:',best[0], 'of 3',flush=True)

if __name__=='__main__':
    frame_train()
    scene.camera=bpy.data.objects['01 | Aerial city reveal']
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True)

from pathlib import Path
import sys,bpy
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    gpu=any(d.use for d in prefs.devices)
except Exception:gpu=False
shots=[('04 | Flood-edge evacuation',235,'Flood_Edge_Evacuation.png'),
       ('03 | Street-level evacuation',180,'Evacuation_Street_Level.png'),
       ('03 | Street-level evacuation',300,'Evacuation_Street_Level_Later.png'),
       ('01 | Flood emergency / 3D city',181,'Progressive_Flood_3m.png'),
       ('01 | Flood emergency / 3D city',241,'FloodSafe_3D_City.png')]
for name,frame,file in shots:
    scene=bpy.data.scenes[name];bpy.context.window.scene=scene
    scene.frame_set(frame);scene.cycles.device='GPU' if gpu else 'CPU'
    scene.cycles.samples=16;scene.cycles.use_denoising=True
    scene.render.resolution_x=1600;scene.render.resolution_y=1000
    scene.render.resolution_percentage=100;scene.render.filepath=str(out/file)
    print('RENDER',file,flush=True);bpy.ops.render.render(write_still=True)

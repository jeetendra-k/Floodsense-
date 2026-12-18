from pathlib import Path
import sys,bpy
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='OPTIX';prefs.get_devices()
    for dev in prefs.devices:dev.use=dev.type=='OPTIX'
    gpu=any(d.use for d in prefs.devices)
except Exception:gpu=False
scenarios=[('02 | FloodSafe / Incident command map',241,'FloodSafe_4m_Command_Map.png'),
           ('02 | FloodSafe / Incident command map',361,'FloodSafe_6m_Command_Map.png'),
           ('01 | Flood emergency / 3D city',241,'FloodSafe_3D_City.png')]
for name,frame,file in scenarios:
    if '--maps-only' in sys.argv and name.startswith('01'): continue
    scene=bpy.data.scenes[name]
    scene.frame_set(frame);scene.cycles.device='GPU' if gpu else 'CPU'
    scene.render.filepath=str(out/file);scene.cycles.samples=16
    bpy.context.window.scene=scene
    print('RENDER',file,flush=True)
    bpy.ops.render.render(write_still=True)

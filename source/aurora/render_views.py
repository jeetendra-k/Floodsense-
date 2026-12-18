import sys
from pathlib import Path
import bpy

out = Path(sys.argv[sys.argv.index('--')+1])
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.use_denoising=True
scene.cycles.samples=24
try:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    prefs.get_devices()
    found=False
    for device in prefs.devices:
        device.use=device.type=='OPTIX'
        found |= device.use
    if found:
        scene.cycles.device='GPU'
        print('Rendering on RTX GPU (OptiX)',flush=True)
except Exception as exc:
    print('GPU unavailable',exc,flush=True)
scene.render.resolution_x=1600
scene.render.resolution_y=1000
scene.frame_set(96)
for camera, filename in [('01 | Aerial city reveal','Aurora_overview.png'),('03 | Helios energy campus','Helios_campus.png'),('02 | Transit corridor','Transit_corridor.png')]:
    if len(sys.argv)>sys.argv.index('--')+2 and filename!=sys.argv[sys.argv.index('--')+2]: continue
    scene.camera=bpy.data.objects[camera]
    scene.render.filepath=str(out/filename)
    print('RENDER',filename,flush=True)
    bpy.ops.render.render(write_still=True)

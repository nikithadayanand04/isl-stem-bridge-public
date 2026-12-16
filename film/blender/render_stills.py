"""Render chosen frames as stills: Blender -b scene.blend --python render_stills.py -- outdir pct f1 f2 ..."""
import bpy, sys, time, os
argv = sys.argv[sys.argv.index('--') + 1:]
out, pct, frames = argv[0], int(argv[1]), [int(a) for a in argv[2:]]
sc = bpy.context.scene
sc.render.resolution_percentage = pct
os.makedirs(out, exist_ok=True)
for f in frames:
    t = time.time()
    sc.frame_set(f)
    sc.render.filepath = os.path.join(out, f'{os.path.splitext(os.path.basename(bpy.data.filepath))[0]}_{f:04d}.png')
    bpy.ops.render.render(write_still=True)
    print(f'STILL frame {f} {time.time()-t:.1f}s')

import bpy, numpy as np, sys
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 12; sc.cycles.use_denoising = False
    w = bpy.data.worlds.new('w'); sc.world = w; w.color = (0.25,0.27,0.32)
    for loc, e, c in (((3,-4,4),500,(1,.9,.75)),((-4,-1,3),200,(.6,.7,1)),((0,4,3),300,(1,.7,.4))):
        l = bpy.data.lights.new('l','AREA'); l.energy = e; l.color = c; l.size = 2; o = bpy.data.objects.new('l', l); o.location = loc; sc.collection.objects.link(o)
        from mathutils import Vector
        o.rotation_euler = (Vector((0,0,1.1))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
def add(name, V, F, color=(.6,.4,.3), rough=.5, metal=0, smooth=True, offset=(0,0,0)):
    P = np.c_[V[:,0], -V[:,2], V[:,1]] + np.array(offset); m = bpy.data.meshes.new(name); m.from_pydata(P.tolist(), [], [list(map(int,f)) for f in F]); m.validate()
    if smooth: m.shade_smooth()
    mt = bpy.data.materials.new(name); mt.use_nodes = True; b = mt.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*color,1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    m.materials.append(mt); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); return o
def shot(path, cam=(0,-6,1.1), at=(0,0,0.95), res=(500,900), lens=70):
    from mathutils import Vector
    sc = bpy.context.scene; c = bpy.data.cameras.new('c'); c.lens = lens; o = bpy.data.objects.new('c', c); sc.collection.objects.link(o); o.location = cam; o.rotation_euler = (Vector(at)-Vector(cam)).to_track_quat('-Z','Y').to_euler(); sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = path; sc.render.image_settings.file_format = 'JPEG'; sc.view_settings.view_transform = 'Standard'; bpy.ops.render.render(write_still=True)

"""
Build Stage 2 Reusable Prop Assets:
1. assets/props/shiwen_array.blend  (12 3D extruded jade-cyan ink Shiwen runes from SVGs)
2. assets/props/black_dragon.blend  (Stylized ink-black Jiao Dragon with gold neck ring & Curve rig)
Also renders 960x540 previews to assets/previews/.
"""
import os
import math
import bpy
import bmesh
from mathutils import Vector

ROOT = r"c:\Users\Administrator\project\dadaozhenfeng"
PROPS_DIR = os.path.join(ROOT, "assets", "props")
PREVIEW_DIR = os.path.join(ROOT, "assets", "previews")
SVG_DIR = os.path.join(ROOT, "assets", "textures", "shiwen_svgs")
SCALE_TEX = os.path.join(ROOT, "assets", "textures", "dragon_scale_tile.png")
os.makedirs(PROPS_DIR, exist_ok=True)
os.makedirs(PREVIEW_DIR, exist_ok=True)


def reset_scene(bg_color=(1.0, 1.0, 1.0, 1.0)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'

    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = bg_color
        bg.inputs[1].default_value = 1.0
    return scene


def add_camera(loc, target=(0, 0, 0), lens=50.0):
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = lens
    cam = bpy.data.objects.new("Camera", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = Vector(loc)
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = cam
    return cam


def add_sun(loc=(5, -5, 8), energy=3.0):
    light_data = bpy.data.lights.new("Sun", type='SUN')
    light_data.energy = energy
    light = bpy.data.objects.new("Sun", light_data)
    bpy.context.scene.collection.objects.link(light)
    light.location = Vector(loc)
    direction = Vector((0, 0, 0)) - light.location
    light.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return light


def make_shiwen_material():
    mat = bpy.data.materials.new("Mat_Shiwen_Jade")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.35
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.25

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.5
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.015, 0.22, 0.24, 1.0)  # deep ink-teal
    e_mid = ramp.color_ramp.elements.new(0.55)
    e_mid.color = (0.04, 0.56, 0.58, 1.0)  # jade cyan
    ramp.color_ramp.elements[-1].position = 0.82
    ramp.color_ramp.elements[-1].color = (0.14, 0.78, 0.78, 1.0)  # bright celadon

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_shiwen_array():
    scene = reset_scene(bg_color=(0.04, 0.06, 0.07, 1.0))
    mat = make_shiwen_material()
    col = bpy.data.collections.new("Shiwen_Master")
    scene.collection.children.link(col)

    svg_files = sorted([f for f in os.listdir(SVG_DIR) if f.lower().endswith(".svg")])
    objs = []
    for idx, fname in enumerate(svg_files):
        fpath = os.path.join(SVG_DIR, fname)
        before = set(bpy.data.objects)
        bpy.ops.import_curve.svg(filepath=fpath)
        imported = [o for o in bpy.data.objects if o not in before]
        if not imported:
            continue

        # Extrude and convert curves to mesh, then join into one clean rune mesh
        bpy.ops.object.select_all(action='DESELECT')
        meshes = []
        for o in imported:
            o.data.dimensions = '2D'
            o.data.fill_mode = 'BOTH'
            o.data.extrude = 0.008
            o.data.bevel_depth = 0.0025
            o.data.bevel_resolution = 2
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.convert(target='MESH')
            meshes.append(bpy.context.active_object)
            bpy.ops.object.select_all(action='DESELECT')

        for m in meshes:
            m.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        if len(meshes) > 1:
            bpy.ops.object.join()
        rune = bpy.context.active_object
        rune.name = os.path.splitext(fname)[0]

        # Normalize scale to ~1.0m width/height and center origin
        bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
        rune.location = (0, 0, 0)
        max_dim = max(rune.dimensions.x, rune.dimensions.y, 1e-5)
        scale_fac = 1.0 / max_dim
        rune.scale = (scale_fac, scale_fac, scale_fac * 1.4)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        rune.rotation_euler = (math.radians(90), 0, 0)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

        rune.data.materials.clear()
        rune.data.materials.append(mat)

        # Move to Shiwen_Master collection and arrange in 4x3 grid for preview
        for c in list(rune.users_collection):
            c.objects.unlink(rune)
        col.objects.link(rune)

        row = idx // 4
        c_idx = idx % 4
        rune.location = ((c_idx - 1.5) * 1.45, 0.0, (1 - row) * 1.45)
        objs.append(rune)

    # Remove empty SVG collections
    for c in list(bpy.data.collections):
        if c != col and len(c.objects) == 0:
            bpy.data.collections.remove(c)

    add_sun((4, -6, 6), energy=3.5)
    add_camera((0, -7.2, 0), target=(0, 0, 0), lens=45)

    out_blend = os.path.join(PROPS_DIR, "shiwen_array.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    scene.render.filepath = os.path.join(PREVIEW_DIR, "preview_shiwen_array.png")
    bpy.ops.render.render(write_still=True)
    print(f"Built {out_blend} with {len(objs)} runes.")


def make_ink_dragon_material():
    mat = bpy.data.materials.new("Mat_Ink_Dragon")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0

    # Pure ink black with crisp subtle white scale lines
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (14.0, 2.5, 1.0)

    if os.path.exists(SCALE_TEX):
        tex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(SCALE_TEX, check_existing=True)
        img.pack()
        tex.image = img
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.01, 0.01, 0.012, 1.0)
        ramp.color_ramp.elements[1].position = 0.85
        ramp.color_ramp.elements[1].color = (0.18, 0.19, 0.21, 1.0)
        nt.links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    else:
        emit.inputs["Color"].default_value = (0.01, 0.01, 0.01, 1.0)

    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_flat_emission_mat(name, color, strength=1.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*color, 1.0)
    emit.inputs["Strength"].default_value = strength
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def build_black_dragon():
    scene = reset_scene(bg_color=(0.82, 0.91, 0.97, 1.0))
    col = bpy.data.collections.new("Black_Jiao_Dragon")
    scene.collection.children.link(col)

    mat_ink = make_ink_dragon_material()
    mat_black = make_flat_emission_mat("Mat_Pure_Ink", (0.008, 0.008, 0.01), 1.0)
    mat_gold = make_flat_emission_mat("Mat_Dragon_GoldRing", (1.0, 0.84, 0.02), 1.8)

    # 1. Path curve (S-wave for swimming)
    curve_data = bpy.data.curves.new("Dragon_Path", type='CURVE')
    curve_data.dimensions = '3D'
    spline = curve_data.splines.new('BEZIER')
    pts = [
        (-5.0, 0.0, -0.4),
        (-2.5, 0.6, 0.8),
        (0.0, -0.5, -0.3),
        (2.5, 0.4, 0.7),
        (5.0, 0.0, 0.1),
    ]
    spline.bezier_points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        bp = spline.bezier_points[i]
        bp.co = Vector(p)
        bp.handle_left_type = 'AUTO'
        bp.handle_right_type = 'AUTO'
    path_obj = bpy.data.objects.new("Dragon_Path", curve_data)
    col.objects.link(path_obj)

    # 2. Serpentine body mesh along X axis (length = 8.0m, head at -4.0, tail at +4.0)
    bm = bmesh.new()
    segs = 64
    rings = 16
    length = 8.0
    prev_ring = None
    uv_layer = bm.loops.layers.uv.new("UVMap")

    for i in range(segs + 1):
        t = i / segs  # 0=head, 1=tail
        x = (t - 0.5) * length
        # Taper profile: head bulge -> sleek body -> sharp tail
        if t < 0.08:
            r = 0.24 + 0.10 * math.sin(t / 0.08 * math.pi)
        elif t < 0.72:
            r = 0.30 * (1.0 - 0.25 * (t - 0.08) / 0.64)
        else:
            r = 0.225 * max(0.08, (1.0 - (t - 0.72) / 0.28) ** 1.3)

        ring = []
        for j in range(rings):
            ang = 2.0 * math.pi * j / rings
            # Slight dorsal spine ridge at top (ang == pi/2)
            ridge = 0.09 if (j == rings // 4 and i % 2 == 0 and 0.06 < t < 0.94) else 0.0
            y = math.cos(ang) * r
            z = math.sin(ang) * (r + ridge)
            v = bm.verts.new((x, y, z))
            ring.append(v)

        if prev_ring is not None:
            for j in range(rings):
                jn = (j + 1) % rings
                f = bm.faces.new((prev_ring[j], prev_ring[jn], ring[jn], ring[j]))
                for loop in f.loops:
                    u = (loop.vert.co.x / length + 0.5)
                    v_ang = math.atan2(loop.vert.co.z, loop.vert.co.y) / (2.0 * math.pi) + 0.5
                    loop[uv_layer].uv = (u, v_ang)
        prev_ring = ring

    body_mesh = bpy.data.meshes.new("Dragon_Body_Mesh")
    bm.to_mesh(body_mesh)
    bm.free()
    body_obj = bpy.data.objects.new("Dragon_Body", body_mesh)
    col.objects.link(body_obj)
    body_obj.data.materials.append(mat_ink)

    # 3. Stylized Dragon Head (upper jaw, lower jaw, horns, whiskers) attached near x = -4.0
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.28, radius2=0.08, depth=0.85, location=(-4.25, 0, 0.10), rotation=(0, math.radians(-80), 0))
    upper_jaw = bpy.context.active_object
    upper_jaw.name = "Dragon_UpperJaw"
    upper_jaw.data.materials.append(mat_black)

    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.22, radius2=0.06, depth=0.70, location=(-4.18, 0, -0.14), rotation=(0, math.radians(-110), 0))
    lower_jaw = bpy.context.active_object
    lower_jaw.name = "Dragon_LowerJaw"
    lower_jaw.data.materials.append(mat_black)

    # Horns
    horns = []
    for side in (-1, 1):
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.055, radius2=0.01, depth=0.65, location=(-3.78, side * 0.16, 0.38), rotation=(side * math.radians(22), math.radians(40), 0))
        h = bpy.context.active_object
        h.data.materials.append(mat_black)
        horns.append(h)

    # 4. Golden Neck Ring (signature visual from S03-S05!)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.31, minor_radius=0.055, location=(-3.45, 0, 0), rotation=(0, math.radians(90), 0))
    gold_ring = bpy.context.active_object
    gold_ring.name = "Dragon_GoldRing"
    gold_ring.data.materials.append(mat_gold)

    # 5. Four stylized claws along body
    claws = []
    for cx in (-2.1, 1.1):
        for side in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.06, depth=0.55, location=(cx, side * 0.30, -0.25), rotation=(side * math.radians(38), math.radians(15), 0))
            arm = bpy.context.active_object
            arm.data.materials.append(mat_black)
            claws.append(arm)
            for toe in (-0.35, 0.0, 0.35):
                bpy.ops.mesh.primitive_cone_add(vertices=5, radius1=0.03, radius2=0.005, depth=0.28, location=(cx - 0.14, side * 0.48 + toe * 0.15, -0.50), rotation=(side * math.radians(20) + toe, math.radians(-55), 0))
                t_obj = bpy.context.active_object
                t_obj.data.materials.append(mat_black)
                claws.append(t_obj)

    # Join all dragon parts into one clean mesh with multiple material slots!
    parts = [body_obj, upper_jaw, lower_jaw, gold_ring] + horns + claws
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        for c in list(p.users_collection):
            c.objects.unlink(p)
        col.objects.link(p)
        p.select_set(True)
    bpy.context.view_layer.objects.active = body_obj
    bpy.ops.object.join()
    dragon = bpy.context.active_object
    dragon.name = "Black_Jiao_Dragon"

    # Add Curve modifier so it follows Dragon_Path seamlessly
    mod = dragon.modifiers.new("SwimPath", type='CURVE')
    mod.object = path_obj
    mod.deform_axis = 'POS_X'

    add_sun((3, -6, 8), energy=2.5)
    add_camera((0, -9.5, 0.6), target=(0, 0, 0.1), lens=45)

    out_blend = os.path.join(PROPS_DIR, "black_dragon.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    scene.render.filepath = os.path.join(PREVIEW_DIR, "preview_black_dragon.png")
    bpy.ops.render.render(write_still=True)
    print(f"Built {out_blend}")


if __name__ == "__main__":
    build_shiwen_array()
    build_black_dragon()

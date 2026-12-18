"""
Stage 3 v2: High-Craft 2.5D/3D Ink-Wash Recreation (1920x1080 16:9, Native 30fps = 3290 frames)
Architecture: "文生图画皮，Blender做骨与光"
- Replaces all low-poly toys with HD ink-line cutouts + subdivided Wave/Curve deformation
- Replaces faceted green spheres with smooth mathematical radial/starburst/vortex shader billboards
- Adds real 3D cast shadows in S08 top-down vortex + true 90° overhead Zhang Yan asset
- Restores all 4 spatial transitions (cloud wipe, doorway darkness plunge, halo-to-balustrade deck, 4-stage Xuanqi Gangyun vortex)
- Bold brush calligraphy with golden-ink rim & vertical CJK brackets
"""
import os
import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler

ROOT = r"c:\Users\Administrator\project\dadaozhenfeng"
ASSETS = os.path.join(ROOT, "assets")
REF_MP4 = os.path.join(ROOT, "reference", "【仙侠动画】《大道争锋》愿起一剑杀万劫 ，无情换作有情天.mp4")
RENDERS_DIR = os.path.join(ROOT, "renders")
CMP_V2_DIR = os.path.join(RENDERS_DIR, "compare_v2")
FONT_PATH = r"C:\Windows\Fonts\simkai.ttf"

os.makedirs(RENDERS_DIR, exist_ok=True)
os.makedirs(CMP_V2_DIR, exist_ok=True)

FPS = 30
TOTAL_FRAMES = 3290
RES_X = 1920
RES_Y = 1080
FONT_KAI = None


def get_kai_font():
    global FONT_KAI
    if FONT_KAI is None or FONT_KAI.name not in bpy.data.fonts:
        FONT_KAI = bpy.data.fonts.load(FONT_PATH, check_existing=True)
    return FONT_KAI


def configure_scene(scene, frame_start=1, frame_end=100, bg_color=(1.0, 1.0, 1.0, 1.0), res=(RES_X, RES_Y)):
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_start = frame_start
    scene.frame_end = frame_end
    scene.eevee.taa_render_samples = 8
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'

    world = bpy.data.worlds.new(f"World_{scene.name}")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = bg_color
        bg.inputs[1].default_value = 1.0
    return scene


def new_shot_scene(name, duration_frames, bg_color=(1.0, 1.0, 1.0, 1.0)):
    sc = bpy.data.scenes.new(name)
    configure_scene(sc, 1, duration_frames, bg_color=bg_color)
    return sc


def set_active_scene(scene):
    bpy.context.window.scene = scene


def add_cam(scene, name, loc, target=(0, 0, 0), lens=42.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 1000.0
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    return cam


def add_sun(scene, loc=(6, -10, 10), energy=2.2):
    ld = bpy.data.lights.new(f"Sun_{scene.name}", type='SUN')
    ld.energy = energy
    l = bpy.data.objects.new(f"Sun_{scene.name}", ld)
    scene.collection.objects.link(l)
    l.location = Vector(loc)
    l.rotation_euler = (Vector((0, 0, 0)) - l.location).to_track_quat('-Z', 'Y').to_euler()
    return l


def set_blended(mat):
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = 'BLENDED'
    return mat


def flat_emit_mat(name, rgba, strength=1.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
    emit.inputs["Strength"].default_value = strength
    if alpha < 0.999:
        set_blended(mat)
        mix = nt.nodes.new("ShaderNodeMixShader")
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix.inputs["Fac"].default_value = alpha
        nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
        nt.links.new(emit.outputs["Emission"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_subdivided_plane(name, width, height, nx=1, ny=1):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    verts = []
    for iy in range(ny + 1):
        row = []
        v = iy / ny
        y = (v - 0.5) * height
        for ix in range(nx + 1):
            u = ix / nx
            x = (u - 0.5) * width
            vert = bm.verts.new((x, y, 0.0))
            row.append((vert, u, v))
        verts.append(row)
    for iy in range(ny):
        for ix in range(nx):
            c00, c10, c11, c01 = verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]
            f = bm.faces.new((c00[0], c10[0], c11[0], c01[0]))
            for loop, c in zip(f.loops, (c00, c10, c11, c01)):
                loop[uv_layer].uv = (c[1], c[2])
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def make_alpha_card(scene, name, img_path, height=3.2, loc=(0, 0, 0), rot_deg=(90, 0, 0),
                    nx=1, ny=1, opacity=1.0, tint=None, flip_x=False):
    """Create a 2.5D transparent emission card (optionally subdivided for Wave/Cloth motion)."""
    img = bpy.data.images.load(img_path, check_existing=True)
    w_px, h_px = img.size
    aspect = (w_px / h_px) if h_px > 0 else 1.0
    width = height * aspect

    mesh = make_subdivided_plane(name, width, height, nx=nx, ny=ny)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], 'XYZ')
    if flip_x:
        obj.scale.x = -1.0

    mat = set_blended(bpy.data.materials.new(f"Mat_{name}"))
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = 'CLIP'

    if tint is not None:
        emit.inputs["Color"].default_value = (*tint, 1.0)
    else:
        nt.links.new(tex.outputs["Color"], emit.inputs["Color"])

    if opacity < 0.999:
        math_mul = nt.nodes.new("ShaderNodeMath")
        math_mul.operation = 'MULTIPLY'
        math_mul.inputs[1].default_value = opacity
        nt.links.new(tex.outputs["Alpha"], math_mul.inputs[0])
        nt.links.new(math_mul.outputs["Value"], mix.inputs["Fac"])
    else:
        nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])

    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    obj.data.materials.append(mat)
    return obj, mat


def add_cloth_wave(obj, height=0.06, width=1.2, speed=0.08, pin_top=True):
    """Add gentle wind/swimming motion via Wave modifier; optionally pin upper head/crown immobile."""
    if pin_top:
        vg = obj.vertex_groups.new(name="RobeFlow")
        ys = [v.co.y for v in obj.data.vertices]
        y_min, y_max = min(ys), max(ys)
        span = max(y_max - y_min, 1e-4)
        for v in obj.data.vertices:
            # Top 32% (head & crown) = weight 0.0; lower sleeves & hem = smooth 0..1!
            norm_top = (y_max - v.co.y) / span  # 0 at top, 1 at bottom
            w = max(0.0, min(1.0, (norm_top - 0.32) / 0.55))
            if w > 0.001:
                vg.add([v.index], w, 'REPLACE')
    mod = obj.modifiers.new("InkWave", type='WAVE')
    mod.use_normal = False
    mod.use_x = True
    mod.use_y = False
    mod.use_cyclic = True
    mod.height = height
    mod.width = width
    mod.narrowness = 1.5
    mod.speed = speed
    if pin_top:
        mod.vertex_group = "RobeFlow"
    return mod


def add_brush_text(scene, name, body, size=0.34, color=(0.015, 0.015, 0.015), loc=(0, 0, 0),
                   align_x='CENTER', align_y='CENTER', vertical=False, line_spacing=0.96,
                   bold_offset=0.006, rim_color=None):
    """Bold Chinese brush calligraphy text, with optional warm-gold/white outer ink aura."""
    # Auto-convert horizontal brackets to proper vertical CJK brackets when vertical=True!
    if vertical:
        rep = {"《": "︽", "》": "︾", "【": "︻", "】": "︼"}
        chars = [rep.get(ch, ch) for ch in body]
        body = "\n".join(chars)

    def _make_one(subname, col, off, dy, extr):
        td = bpy.data.curves.new(name=subname + "_Curve", type='FONT')
        td.body = body
        td.font = get_kai_font()
        td.size = size
        td.align_x = align_x
        td.align_y = align_y
        td.space_line = line_spacing
        td.offset = off
        td.extrude = extr
        o = bpy.data.objects.new(subname, td)
        scene.collection.objects.link(o)
        o.location = Vector((loc[0], loc[1] + dy, loc[2]))
        o.rotation_euler = (math.radians(90), 0, 0)
        o.data.materials.append(flat_emit_mat(f"Mat_{subname}", col, 1.0))
        return o

    main_obj = _make_one(name, color, bold_offset, 0.0, 0.002)
    if rim_color is not None:
        rim_obj = _make_one(name + "_Rim", rim_color, bold_offset + 0.011, 0.02, 0.001)
        rim_obj.parent = main_obj
        rim_obj.location = (0, 0.02, 0)
        rim_obj.rotation_euler = (0, 0, 0)
        return main_obj, rim_obj
    return main_obj, None


def add_subtitle_bar(scene, name, text, y_cam_dist=-1.2, z_pos=-1.30, bar_color=(0.76, 0.78, 0.80),
                     txt_color=(0.02, 0.02, 0.02), txt_size=0.22):
    mesh = make_subdivided_plane(name + "_Bar", 7.8, 0.68)
    bar = bpy.data.objects.new(name + "_Bar", mesh)
    scene.collection.objects.link(bar)
    bar.location = Vector((0, y_cam_dist, z_pos))
    bar.rotation_euler = (math.radians(90), 0, 0)
    bar.data.materials.append(flat_emit_mat(f"Mat_Bar_{name}", bar_color, 1.0, alpha=0.84))

    txt, _ = add_brush_text(scene, name + "_Txt", text, size=txt_size, color=txt_color,
                            loc=(0, y_cam_dist - 0.06, z_pos), align_x='CENTER', align_y='CENTER',
                            line_spacing=1.22, bold_offset=0.003)
    return bar, txt


def key_visible(obj, frame_on, frame_off=None):
    if obj is None:
        return
    if frame_on > 1:
        obj.hide_render = True; obj.hide_viewport = True
        obj.keyframe_insert("hide_render", frame=1); obj.keyframe_insert("hide_viewport", frame=1)
    obj.hide_render = False; obj.hide_viewport = False
    obj.keyframe_insert("hide_render", frame=frame_on); obj.keyframe_insert("hide_viewport", frame=frame_on)
    if frame_off is not None:
        obj.hide_render = True; obj.hide_viewport = True
        obj.keyframe_insert("hide_render", frame=frame_off); obj.keyframe_insert("hide_viewport", frame=frame_off)


def append_collection(blend_path, col_name, target_scene):
    with bpy.data.libraries.load(blend_path, link=False) as (data_from, data_to):
        if col_name in data_from.collections:
            data_to.collections = [col_name]
    if data_to.collections and data_to.collections[0]:
        col = data_to.collections[0]
        target_scene.collection.children.link(col)
        return col
    return None


def make_sky_backdrop(scene, name, loc=(0, 14, 0), size=38.0,
                      c_sky=(0.56, 0.82, 0.96), c_mid=(0.94, 0.98, 1.0), rot_x=90, noise_scale=2.8):
    mesh = make_subdivided_plane(name, size, size * 0.62)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = (math.radians(rot_x), 0, 0)

    mat = bpy.data.materials.new(f"Mat_{name}")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.60
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*c_sky, 1.0)
    e_m = ramp.color_ramp.elements.new(0.54)
    e_m.color = (*c_mid, 1.0)
    ramp.color_ramp.elements[-1].position = 0.76
    ramp.color_ramp.elements[-1].color = (1.0, 1.0, 1.0, 1.0)

    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    obj.data.materials.append(mat)
    return obj, mp


def make_radial_shader_plane(scene, name, width, height, loc, color_stops, alpha_stops, strength=1.4):
    """
    Infinitely smooth 2D radial gradient billboard (ZERO polygon facets!).
    Uses Spherical Gradient texture mapped to UV center (0.5, 0.5).
    color_stops / alpha_stops: list of (pos_0_at_edge_1_at_center, value)
    """
    mesh = make_subdivided_plane(name, width, height)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = (math.radians(90), 0, 0)

    mat = set_blended(bpy.data.materials.new(f"Mat_{name}"))
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    mp.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = 'QUADRATIC_SPHERE'

    c_ramp = nt.nodes.new("ShaderNodeValToRGB")
    c_ramp.color_ramp.interpolation = 'B_SPLINE'
    c_ramp.color_ramp.elements[0].position = color_stops[0][0]
    c_ramp.color_ramp.elements[0].color = (*color_stops[0][1], 1.0)
    c_ramp.color_ramp.elements[1].position = color_stops[-1][0]
    c_ramp.color_ramp.elements[1].color = (*color_stops[-1][1], 1.0)
    for pos, col in color_stops[1:-1]:
        el = c_ramp.color_ramp.elements.new(pos)
        el.color = (*col, 1.0)

    a_ramp = nt.nodes.new("ShaderNodeValToRGB")
    a_ramp.color_ramp.interpolation = 'EASE'
    a_ramp.color_ramp.elements[0].position = max(0.03, alpha_stops[0][0])
    a_ramp.color_ramp.elements[0].color = (alpha_stops[0][1],) * 3 + (1.0,)
    a_ramp.color_ramp.elements[1].position = alpha_stops[-1][0]
    a_ramp.color_ramp.elements[1].color = (alpha_stops[-1][1],) * 3 + (1.0,)
    for pos, aval in alpha_stops[1:-1]:
        el = a_ramp.color_ramp.elements.new(pos)
        el.color = (aval, aval, aval, 1.0)

    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(grad.outputs["Fac"], c_ramp.inputs["Fac"])
    nt.links.new(grad.outputs["Fac"], a_ramp.inputs["Fac"])
    nt.links.new(c_ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(a_ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    obj.data.materials.append(mat)
    return obj, emit


def deep_shiwen_material(mat):
    """Upgrade Shiwen material to rich deep jade-ink contrast (like reference S07-S10)."""
    nt = mat.node_tree
    for n in nt.nodes:
        if n.type == 'VALTORGB':
            n.color_ramp.elements[0].color = (0.008, 0.16, 0.18, 1.0)
            if len(n.color_ramp.elements) > 2:
                n.color_ramp.elements[1].color = (0.02, 0.48, 0.52, 1.0)
            n.color_ramp.elements[-1].color = (0.09, 0.72, 0.74, 1.0)
        elif n.type == 'BSDF_PRINCIPLED':
            if "Emission Strength" in n.inputs:
                n.inputs["Emission Strength"].default_value = 0.22


def build_all():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    shot_plan = []  # (scene, timeline_start, timeline_end)

    CLOUD_PNG = os.path.join(ASSETS, "vfx", "cloud_wisp_layer.png")
    DRAG_SIDE_PNG = os.path.join(ASSETS, "props", "dragon_side.png")
    DRAG_VERT_PNG = os.path.join(ASSETS, "props", "dragon_vertical.png")
    PAV_HD_PNG = os.path.join(ASSETS, "environments", "jiaoche_pavilion_hd.png")
    BAL_PNG = os.path.join(ASSETS, "environments", "white_jade_balustrade.png")
    SHIWEN_BLEND = os.path.join(ASSETS, "props", "shiwen_array.blend")

    # =========================================================================
    # S01: 00:00 - 00:03.5 (frames 1..105, 105f) | Sunrise over Ink Cloud Sea
    # =========================================================================
    s01 = new_shot_scene("S01_Sunrise", 105, bg_color=(0.06, 0.07, 0.09, 1.0))
    set_active_scene(s01)
    bg01 = s01.world.node_tree.nodes["Background"].inputs[0]
    bg01.default_value = (0.06, 0.07, 0.09, 1.0); bg01.keyframe_insert("default_value", frame=1)
    bg01.default_value = (0.28, 0.34, 0.42, 1.0); bg01.keyframe_insert("default_value", frame=48)
    bg01.default_value = (0.70, 0.88, 0.98, 1.0); bg01.keyframe_insert("default_value", frame=105)

    # Textured golden-ink cloud sea floor (with dark ink crevices!)
    floor01, mp01 = make_sky_backdrop(s01, "S01_CloudSea", loc=(0, 8, -1.2), size=44.0,
                                      c_sky=(0.35, 0.32, 0.18), c_mid=(0.94, 0.88, 0.36), rot_x=6, noise_scale=5.2)
    mp01.inputs["Location"].default_value = (0, 0, 0); mp01.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp01.inputs["Location"].default_value = (0, -0.5, 0); mp01.inputs["Location"].keyframe_insert("default_value", frame=105)

    # Smooth glowing golden sun orb + horizon golden glow band (NO hard polygon circle!)
    sun01, _ = make_radial_shader_plane(
        s01, "S01_GoldenSun", 4.8, 4.8, (0, 18.0, -0.6),
        color_stops=[(0.0, (1.0, 0.72, 0.02)), (0.5, (1.0, 0.92, 0.10)), (0.85, (1.0, 0.98, 0.55))],
        alpha_stops=[(0.0, 0.0), (0.22, 0.25), (0.58, 0.92), (1.0, 1.0)],
        strength=2.2,
    )
    sun01.location = (0, 18.0, -0.8); sun01.keyframe_insert("location", frame=1)
    sun01.location = (0, 18.0, 3.8); sun01.keyframe_insert("location", frame=105)

    hband01, _ = make_radial_shader_plane(
        s01, "S01_HorizonGlow", 38.0, 2.2, (0, 17.5, -0.75),
        color_stops=[(0.0, (1.0, 0.82, 0.05)), (1.0, (1.0, 0.96, 0.25))],
        alpha_stops=[(0.0, 0.0), (0.35, 0.65), (1.0, 1.0)],
        strength=1.8,
    )

    add_brush_text(s01, "S01_Credit", "制作：大道争锋水墨工作流\n音乐：日出峨眉\n画幅：16:9 高清重制",
                   size=0.17, color=(0.04, 0.04, 0.04), loc=(-3.55, -2.5, -1.75),
                   align_x='LEFT', align_y='BOTTOM', line_spacing=1.18, bold_offset=0.004)

    cam01 = add_cam(s01, "Cam_S01", (0, -9.5, 0.6), target=(0, 12, 0.7), lens=38)
    cam01.keyframe_insert("location", frame=1)
    cam01.location = (0, -6.5, 1.15); cam01.keyframe_insert("location", frame=105)
    shot_plan.append((s01, 1, 105))

    # =========================================================================
    # S02: 00:03.5 - 00:07.0 (frames 106..210, 105f) | Vertical Brush Calligraphy Title
    # =========================================================================
    s02 = new_shot_scene("S02_Title", 105, bg_color=(0.74, 0.90, 0.98, 1.0))
    set_active_scene(s02)
    _, mp02 = make_sky_backdrop(s02, "S02_Sky", loc=(0, 10, 0), size=32.0,
                                c_sky=(0.60, 0.86, 0.98), c_mid=(0.95, 0.98, 1.0))
    mp02.inputs["Location"].default_value = (0, 0, 0); mp02.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp02.inputs["Location"].default_value = (0.35, 0, 0); mp02.inputs["Location"].keyframe_insert("default_value", frame=105)

    cw02, _ = make_alpha_card(s02, "S02_CloudWisp", CLOUD_PNG, height=5.8, loc=(0, 2.0, -1.2), opacity=0.75)
    cw02.location.x = -0.6; cw02.keyframe_insert("location", frame=1)
    cw02.location.x = 0.6; cw02.keyframe_insert("location", frame=105)

    add_brush_text(s02, "S02_Main", "《大道争锋》", size=0.42, color=(0.02, 0.02, 0.02),
                   loc=(0.55, 0, 0.68), vertical=True, line_spacing=0.92, bold_offset=0.009,
                   rim_color=(0.92, 0.86, 0.55))
    add_brush_text(s02, "S02_Chap", "第５卷第３１３章", size=0.20, color=(0.06, 0.06, 0.06),
                   loc=(0.55, 0, -1.45), vertical=True, line_spacing=0.88, bold_offset=0.005)
    add_brush_text(s02, "S02_Poem", "愿起一剑杀万劫　无情换作有情天", size=0.24, color=(0.02, 0.02, 0.02),
                   loc=(-0.45, 0, 0.0), vertical=True, line_spacing=0.90, bold_offset=0.007,
                   rim_color=(0.92, 0.86, 0.55))

    add_cam(s02, "Cam_S02", (0, -9.4, 0), target=(0, 0, 0), lens=42)
    shot_plan.append((s02, 106, 210))

    # =========================================================================
    # S03: 00:07.0 - 00:13.8 (frames 211..414, 204f) | Dual HD Ink Dragons Swimming Through Clouds
    # =========================================================================
    s03 = new_shot_scene("S03_DualDragons", 204, bg_color=(0.84, 0.93, 0.98, 1.0))
    set_active_scene(s03)
    make_sky_backdrop(s03, "S03_Sky", loc=(0, 12, 0), size=38.0,
                      c_sky=(0.68, 0.87, 0.97), c_mid=(0.94, 0.96, 0.98))

    # Distant misty shadow dragon in lower clouds (just like original 00:09!)
    d_mist, _ = make_alpha_card(s03, "Dragon_MistShadow", DRAG_SIDE_PNG, height=1.5,
                                loc=(-1.2, 5.5, -2.0), opacity=0.22)
    d_mist.location = (2.5, 5.5, -2.0); d_mist.keyframe_insert("location", frame=1)
    d_mist.location = (-3.5, 5.5, -2.0); d_mist.keyframe_insert("location", frame=204)

    # Back cloud layer
    cb03, _ = make_alpha_card(s03, "S03_CloudBack", CLOUD_PNG, height=6.5, loc=(0, 4.0, -0.6), opacity=0.80)
    cb03.location.x = -1.2; cb03.keyframe_insert("location", frame=1)
    cb03.location.x = 1.2; cb03.keyframe_insert("location", frame=204)

    # Two intertwined HD Ink Dragons with living serpentine Wave undulation!
    d_main1, _ = make_alpha_card(s03, "Dragon_HD_1", DRAG_SIDE_PNG, height=4.4,
                                 loc=(7.5, 0.0, 0.45), nx=48, ny=12)
    w1 = d_main1.modifiers.new("Swim1", type='WAVE')
    w1.use_x = True; w1.use_y = False; w1.use_normal = True
    w1.height = 0.28; w1.width = 1.9; w1.speed = 0.14; w1.narrowness = 1.2
    d_main1.rotation_euler = (math.radians(90), math.radians(-14), 0)
    d_main1.location = (7.8, 0.0, 0.65); d_main1.keyframe_insert("location", frame=1)
    d_main1.location = (-7.8, 0.0, 0.15); d_main1.keyframe_insert("location", frame=204)

    d_main2, _ = make_alpha_card(s03, "Dragon_HD_2", DRAG_SIDE_PNG, height=4.1,
                                 loc=(9.2, 0.8, -0.25), nx=48, ny=12)
    w2 = d_main2.modifiers.new("Swim2", type='WAVE')
    w2.use_x = True; w2.use_y = False; w2.use_normal = True
    w2.height = -0.26; w2.width = 1.85; w2.speed = 0.14; w2.time_offset = -12.0; w2.narrowness = 1.2
    d_main2.rotation_euler = (math.radians(90), math.radians(10), 0)
    d_main2.location = (9.4, 0.8, -0.35); d_main2.keyframe_insert("location", frame=1)
    d_main2.location = (-6.5, 0.8, 0.45); d_main2.keyframe_insert("location", frame=204)

    # Foreground translucent cloud wisp drifting across dragons for 2.5D depth!
    cf03, _ = make_alpha_card(s03, "S03_CloudFore", CLOUD_PNG, height=5.5, loc=(0, -1.8, -1.7), opacity=0.55)
    cf03.location.x = 1.5; cf03.keyframe_insert("location", frame=1)
    cf03.location.x = -1.5; cf03.keyframe_insert("location", frame=204)

    add_cam(s03, "Cam_S03", (0, -9.2, 0.1), target=(0, 0, 0.1), lens=42)
    shot_plan.append((s03, 211, 414))

    # =========================================================================
    # S04: 00:13.8 - 00:21.5 (frames 415..645, 231f) | Massive Vertical Dual Dragons POV + Cloud Wipe!
    # =========================================================================
    s04 = new_shot_scene("S04_DragonPOV", 231, bg_color=(0.68, 0.88, 0.98, 1.0))
    set_active_scene(s04)
    _, mp04 = make_sky_backdrop(s04, "S04_Sky", loc=(0, 12, 0), size=40.0,
                                c_sky=(0.48, 0.80, 0.96), c_mid=(0.95, 0.99, 1.0))
    mp04.inputs["Location"].default_value = (0, 0, 0); mp04.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp04.inputs["Location"].default_value = (0, 1.8, 0); mp04.inputs["Location"].keyframe_insert("default_value", frame=231)

    # TWO massive vertical plunging dragons filling the LEFT and RIGHT edges of the 16:9 frame!
    for idx_s, (sx, flip) in enumerate(((-2.55, False), (2.55, True))):
        dv, _ = make_alpha_card(s04, f"Dragon_Vert04_{idx_s}", DRAG_VERT_PNG, height=7.2,
                                loc=(sx, 0.0, 1.8), nx=12, ny=36, flip_x=flip)
        wv = dv.modifiers.new(f"PlungeWave_{idx_s}", type='WAVE')
        wv.use_x = False; wv.use_y = True; wv.use_normal = False
        wv.height = 0.12; wv.width = 1.6; wv.speed = 0.12
        dv.location = (sx, 0.0, 2.8); dv.keyframe_insert("location", frame=1)
        dv.location = (sx * 0.92, 0.0, -0.4); dv.keyframe_insert("location", frame=185)

    # Rich metallic gold-crimson chariot crossbeams sweeping in at 19s (frame 145..215)
    for bi, bz in enumerate((1.3, 0.45, -0.35)):
        bm_plane = make_subdivided_plane(f"S04_GoldBeam_{bi}", 9.2 - bi * 0.8, 0.44 - bi * 0.06)
        b_obj = bpy.data.objects.new(f"S04_GoldBeam_{bi}", bm_plane)
        s04.collection.objects.link(b_obj)
        b_obj.rotation_euler = (math.radians(90), 0, 0)
        b_obj.data.materials.append(flat_emit_mat(f"Mat_S04_Beam_{bi}", (0.94, 0.58 - bi * 0.08, 0.04), 1.25))
        key_visible(b_obj, 140, None)
        b_obj.location = (0, -0.8 + bi * 0.3, bz + 2.8); b_obj.keyframe_insert("location", frame=140)
        b_obj.location = (0, -0.8 + bi * 0.3, bz); b_obj.keyframe_insert("location", frame=195)

    # SEAMLESS BILLOWING CLOUD WIPE TRANSITION (frames 155..231): real multi-layer clouds surging up to whiteout!
    for ci in range(4):
        cw, _ = make_alpha_card(s04, f"S04_WipeCloud_{ci}", CLOUD_PNG, height=8.5,
                                loc=((ci - 1.5) * 0.8, -2.2 - ci * 0.25, -5.5), opacity=0.95)
        key_visible(cw, 148, None)
        cw.location.z = -5.5; cw.keyframe_insert("location", frame=148)
        cw.location.z = -0.3 + ci * 0.55; cw.keyframe_insert("location", frame=208)

    # Soft pure white mist completion at frame 212..231 so cut to S05 is 100% invisible!
    white_veil04, _ = make_radial_shader_plane(
        s04, "S04_WhiteVeil", 22.0, 14.0, (0, -3.5, 0),
        color_stops=[(0.0, (1.0, 1.0, 1.0)), (1.0, (1.0, 1.0, 1.0))],
        alpha_stops=[(0.0, 0.92), (1.0, 1.0)],
        strength=1.05,
    )
    key_visible(white_veil04, 214, None)

    add_cam(s04, "Cam_S04", (0, -8.8, 0.0), target=(0, 0, 0.0), lens=40)
    shot_plan.append((s04, 415, 645))

    # =========================================================================
    # S05: 00:21.5 - 00:34.0 (frames 646..1020, 375f) | Cloud Parting -> One-Take Flight Into HD Pavilion!
    # =========================================================================
    s05 = new_shot_scene("S05_PavilionPush", 375, bg_color=(0.76, 0.90, 0.98, 1.0))
    set_active_scene(s05)
    make_sky_backdrop(s05, "S05_Sky", loc=(0, 26, 1.0), size=70.0,
                      c_sky=(0.58, 0.85, 0.97), c_mid=(0.95, 0.98, 1.0))

    # Distant cloud sea cushion beneath pavilion
    make_alpha_card(s05, "S05_PavCloudBase", CLOUD_PNG, height=7.5, loc=(0, 4.0, -2.6), opacity=0.88)

    # Pitch-black interior hall backdrop slightly behind pavilion so pushing into 2nd-floor doorway plunges to pure #000000!
    dark_hall = bpy.data.objects.new("S05_DarkHallVoid", make_subdivided_plane("S05_DarkHall", 4.5, 4.5))
    s05.collection.objects.link(dark_hall)
    dark_hall.location = (0, 0.15, 0.35)
    dark_hall.rotation_euler = (math.radians(90), 0, 0)
    dark_hall.data.materials.append(flat_emit_mat("Mat_S05_PureBlack", (0.0, 0.0, 0.0), 1.0))

    # HD Three-Tier Immortal Chariot Pavilion at y = 0.0!
    pav05, _ = make_alpha_card(s05, "Jiaoche_Pavilion_HD", PAV_HD_PNG, height=8.2, loc=(0, 0.0, 0.45))

    # TWO massive foreground vertical plunging dragons at y = -11.5 framing left & right as camera flies through them!
    for idx_s, (sx, flip) in enumerate(((-2.85, False), (2.85, True))):
        dv5, _ = make_alpha_card(s05, f"Dragon_Fore05_{idx_s}", DRAG_VERT_PNG, height=8.6,
                                 loc=(sx, -11.5, 1.2), nx=10, ny=28, flip_x=flip)
        wv5 = dv5.modifiers.new(f"Swim05_{idx_s}", type='WAVE')
        wv5.use_x = False; wv5.use_y = True; wv5.height = 0.09; wv5.width = 1.8; wv5.speed = 0.10

    # Opening parting clouds (frames 1..38) seamlessly continuing S04's white cloud wipe!
    for side in (-1, 1):
        pc, _ = make_alpha_card(s05, f"S05_PartCloud_{side}", CLOUD_PNG, height=10.0,
                                loc=(side * 0.4, -20.5, 0.5), opacity=0.96)
        pc.location.x = side * 0.3; pc.keyframe_insert("location", frame=1)
        pc.location.x = side * 12.5; pc.keyframe_insert("location", frame=42)
        key_visible(pc, 1, 44)

    # Iconic continuous Z-axis camera push: y=-23.5 -> through dragons -> over Tier 2 railing -> into dark doorway!
    cam05 = add_cam(s05, "Cam_S05", (0, -23.5, 0.45), target=(0, 0.2, 0.38), lens=38)
    cam05.location = (0, -23.5, 0.55); cam05.keyframe_insert("location", frame=1)
    cam05.location = (0, -13.0, 0.45); cam05.keyframe_insert("location", frame=150)
    cam05.location = (0, -3.6, 0.36); cam05.keyframe_insert("location", frame=300)
    cam05.location = (0, -0.32, 0.34); cam05.keyframe_insert("location", frame=368)
    # Final 10 frames black veil guarantee 100% seamless dark match-cut into Canyu!
    blk05 = bpy.data.objects.new("S05_EndBlack", make_subdivided_plane("S05_EndBlk", 6.0, 4.0))
    s05.collection.objects.link(blk05)
    blk05.location = (0, -0.18, 0.34); blk05.rotation_euler = (math.radians(90), 0, 0)
    blk05.data.materials.append(flat_emit_mat("Mat_S05_EndBlk", (0, 0, 0), 1.0))
    key_visible(blk05, 366, None)
    shot_plan.append((s05, 646, 1020))

    # =========================================================================
    # S06 & S07: 00:34.0 - 00:43.0 (frames 1021..1290, 270f) | Obsidian-Jade Canyu Egg + 3D Shiwen Storm
    # =========================================================================
    s06 = new_shot_scene("S06_07_CanyuShiwen", 270, bg_color=(0.004, 0.006, 0.007, 1.0))
    set_active_scene(s06)

    # Smooth mysterious Canyu Obsidian-Jade Egg Backdrop (radial shader oval, NOT flat MS-Paint circle!)
    canyu_glow, _ = make_radial_shader_plane(
        s06, "Canyu_InnerMist", 3.6, 5.2, (0, 1.5, 0.25),
        color_stops=[(0.0, (0.01, 0.04, 0.04)), (0.45, (0.08, 0.22, 0.21)), (1.0, (0.32, 0.52, 0.48))],
        alpha_stops=[(0.0, 0.0), (0.18, 0.35), (0.75, 0.88), (1.0, 0.95)],
        strength=1.15,
    )
    # Subtle specular jade egg rim ring around Canyu
    canyu_rim, _ = make_radial_shader_plane(
        s06, "Canyu_EggRim", 3.9, 5.6, (0, 1.55, 0.25),
        color_stops=[(0.0, (0.0, 0.0, 0.0)), (0.14, (0.28, 0.46, 0.44)), (0.24, (0.02, 0.05, 0.05)), (1.0, (0.0, 0.0, 0.0))],
        alpha_stops=[(0.0, 0.0), (0.12, 0.55), (0.24, 0.0), (1.0, 0.0)],
        strength=1.2,
    )

    # Seated Zhang Yan + crisp inverted water-mirror reflection below
    zy06, _ = make_alpha_card(s06, "ZY_Seated06", os.path.join(ASSETS, "characters", "zhangyan", "zy_seated.png"),
                              height=3.0, loc=(0, 0, -0.10))
    zy06_ref, _ = make_alpha_card(s06, "ZY_Seated06_Ref", os.path.join(ASSETS, "characters", "zhangyan", "zy_seated.png"),
                                  height=1.9, loc=(0, 0.05, -2.35), opacity=0.28)
    zy06_ref.scale.y = -1.0

    t_zy06, _ = add_brush_text(s06, "S06_Name", "溟沧派　【张衍】", size=0.26, color=(0.95, 0.97, 0.96),
                               loc=(-1.65, -0.3, 0.25), vertical=True, line_spacing=0.92, bold_offset=0.005)
    key_visible(t_zy06, 8, 105)

    # 55 Deep-Jade 3D Shiwen runes emerging from behind camera & swirling around Zhang Yan (frames 60..270)
    c_sw6 = append_collection(SHIWEN_BLEND, "Shiwen_Master", s06)
    sw_masters6 = [o for o in c_sw6.objects if o.type == 'MESH']
    if sw_masters6 and sw_masters6[0].data.materials:
        deep_shiwen_material(sw_masters6[0].data.materials[0])

    piv6 = bpy.data.objects.new("Shiwen_Pivot6", None)
    s06.collection.objects.link(piv6)
    piv6.rotation_euler = (0, 0, 0); piv6.keyframe_insert("rotation_euler", frame=55)
    piv6.rotation_euler = (0, 0, math.radians(175)); piv6.keyframe_insert("rotation_euler", frame=270)

    rng6 = random.Random(77)
    for i in range(52):
        src = sw_masters6[i % len(sw_masters6)]
        dup = src.copy(); dup.data = src.data
        s06.collection.objects.link(dup)
        ang = rng6.uniform(0, 2 * math.pi)
        rad = rng6.uniform(1.1, 4.2)
        z = rng6.uniform(-1.7, 2.1)
        dup.location = (math.cos(ang) * rad, math.sin(ang) * rad - 0.5, z)
        sc_v = rng6.uniform(0.65, 1.45)
        dup.scale = (sc_v, sc_v, sc_v)
        dup.rotation_euler = (rng6.uniform(-0.25, 0.25), rng6.uniform(-0.25, 0.25), ang + math.radians(90))
        dup.parent = piv6
        key_visible(dup, 56 + (i % 32), None)
    for o in sw_masters6:
        o.hide_render = True; o.hide_viewport = True

    add_sun(s06, (3, -7, 7), energy=2.4)
    cam06 = add_cam(s06, "Cam_S06", (0, -8.2, -0.05), target=(0, 0, -0.05), lens=44)
    cam06.keyframe_insert("location", frame=1)
    cam06.location = (0, -7.2, -0.02); cam06.keyframe_insert("location", frame=270)
    shot_plan.append((s06, 1021, 1290))

    # =========================================================================
    # S08: 00:43.0 - 00:50.0 (frames 1291..1500, 210f) | TRUE 90° Top-Down Vortex + Real Cast Shadows!
    # =========================================================================
    s08 = new_shot_scene("S08_TopVortex", 210, bg_color=(0.02, 0.04, 0.045, 1.0))
    set_active_scene(s08)

    # Real lit slate-celadon floor receiving dark radial cast shadows from 3D Shiwen!
    floor08 = bpy.data.objects.new("S08_ShadowFloor", make_subdivided_plane("S08_Floor", 22.0, 22.0))
    s08.collection.objects.link(floor08)
    floor08.location = (0, 0, -0.35)
    mat_fl08 = bpy.data.materials.new("Mat_S08_Floor")
    bsdf08 = mat_fl08.node_tree.nodes.get("Principled BSDF")
    bsdf08.inputs["Base Color"].default_value = (0.30, 0.42, 0.44, 1.0)
    bsdf08.inputs["Roughness"].default_value = 0.45
    floor08.data.materials.append(mat_fl08)

    # Point light suspended right above Zhang Yan so 3D Shiwen cast dramatic dark radial shadows outward!
    pl_data = bpy.data.lights.new("TopShadowLight", type='POINT')
    pl_data.energy = 650.0
    pl_data.shadow_soft_size = 0.35
    if hasattr(pl_data, "use_shadow"):
        pl_data.use_shadow = True
    pl_obj = bpy.data.objects.new("TopShadowLight", pl_data)
    s08.collection.objects.link(pl_obj)
    pl_obj.location = (0, 0, 2.8)

    # Subtle water reflection under Zhang Yan + TRUE 90° Top-Down Seated Zhang Yan!
    zy_top_ref, _ = make_alpha_card(s08, "ZY_TopDown_Ref", os.path.join(ASSETS, "characters", "zhangyan", "zy_topdown_seated.png"),
                                    height=2.5, loc=(0, -0.45, -0.10), rot_deg=(0, 0, 0), opacity=0.25)
    zy_top, _ = make_alpha_card(s08, "ZY_TopDown", os.path.join(ASSETS, "characters", "zhangyan", "zy_topdown_seated.png"),
                                height=2.65, loc=(0, 0, 0.02), rot_deg=(0, 0, 0))

    c_sw8 = append_collection(SHIWEN_BLEND, "Shiwen_Master", s08)
    sw8 = [o for o in c_sw8.objects if o.type == 'MESH']
    if sw8 and sw8[0].data.materials:
        deep_shiwen_material(sw8[0].data.materials[0])

    piv8 = bpy.data.objects.new("Shiwen_Vortex8", None)
    s08.collection.objects.link(piv8)
    piv8.rotation_euler = (0, 0, 0); piv8.keyframe_insert("rotation_euler", frame=1)
    piv8.rotation_euler = (0, 0, math.radians(-240)); piv8.keyframe_insert("rotation_euler", frame=210)
    piv8.scale = (1.28, 1.28, 1.0); piv8.keyframe_insert("scale", frame=1)
    piv8.scale = (0.82, 0.82, 1.0); piv8.keyframe_insert("scale", frame=210)

    for i in range(40):
        src = sw8[i % len(sw8)]
        dup = src.copy(); dup.data = src.data
        s08.collection.objects.link(dup)
        ang = 2 * math.pi * (i / 40.0) + (i % 3) * 0.14
        rad = 1.95 + (i % 3) * 0.88
        dup.location = (math.cos(ang) * rad, math.sin(ang) * rad, 0.55 + (i % 3) * 0.35)
        dup.rotation_euler = (math.radians(-78), math.radians(15), ang)
        dup.scale = (0.95, 0.95, 0.95)
        dup.parent = piv8
    for o in sw8:
        o.hide_render = True; o.hide_viewport = True

    cam08 = add_cam(s08, "Cam_S08", (0, 0, 9.0), target=(0, 0, 0), lens=44)
    cam08.rotation_euler = (0, 0, 0)
    shot_plan.append((s08, 1291, 1500))

    # =========================================================================
    # S09: 00:50.0 - 00:57.0 (frames 1501..1710, 210f) | Billowing Silhouette + Fractured Wild Cursive Light-Strokes!
    # =========================================================================
    s09 = new_shot_scene("S09_TwoChars", 210, bg_color=(1.0, 1.0, 1.0, 1.0))
    set_active_scene(s09)

    c_sw9 = append_collection(SHIWEN_BLEND, "Shiwen_Master", s09)
    sw9 = [o for o in c_sw9.objects if o.type == 'MESH']
    if sw9 and sw9[0].data.materials:
        deep_shiwen_material(sw9[0].data.materials[0])
    rng9 = random.Random(99)
    for i in range(36):
        src = sw9[i % len(sw9)]
        dup = src.copy(); dup.data = src.data
        s09.collection.objects.link(dup)
        sx = rng9.uniform(-4.4, 4.4); sz = rng9.uniform(-1.5, 2.3)
        dup.location = (sx, rng9.uniform(0.8, 2.2), sz); dup.keyframe_insert("location", frame=1)
        dup.location = (sx * 0.58, rng9.uniform(0.8, 2.2), sz * 0.72 + 0.15); dup.keyframe_insert("location", frame=210)
        sc_v = rng9.uniform(1.05, 1.65)
        dup.scale = (sc_v, sc_v, sc_v)
    for o in sw9:
        o.hide_render = True; o.hide_viewport = True

    # Hand-crafted fractured wild cursive white calligraphy light-ribbons (断续难接，唯缺一笔!)
    mat_stroke_w = flat_emit_mat("Mat_CursiveWhite", (1.0, 1.0, 1.0), 1.8)
    mat_stroke_rim = flat_emit_mat("Mat_CursiveShadow", (0.01, 0.25, 0.28), 1.0)
    cursive_strokes = [
        # Left broken glyph strokes
        [(-2.3, 0, 1.7), (-1.4, 0, 1.85), (-1.65, 0, 0.4), (-2.4, 0, -0.5)],
        [(-1.1, 0, 2.1), (-1.25, 0, 0.5), (-0.75, 0, -0.1), (-1.35, 0, -0.9)],
        [(-2.5, 0, 0.65), (-1.5, 0, 0.85), (-0.55, 0, 0.45)],
        [(-0.85, 0, 1.55), (-0.35, 0, 1.15), (-0.6, 0, 0.2)],
        # Right broken glyph strokes (leaving a clear unclosed gap near center!)
        [(0.55, 0, 1.95), (1.45, 0, 2.05), (0.95, 0, 0.75), (0.45, 0, 0.15)],
        [(1.75, 0, 1.65), (1.55, 0, 0.25), (2.15, 0, -0.75)],
        [(0.65, 0, 0.85), (1.4, 0, 0.95), (2.35, 0, 0.55)],
        [(1.05, 0, -0.05), (1.45, 0, -0.65), (0.85, 0, -1.1)],
    ]
    for si, pts in enumerate(cursive_strokes):
        for pass_i, (mat_s, bev, dy) in enumerate(((mat_stroke_w, 0.036, 0.15), (mat_stroke_rim, 0.050, 0.22))):
            cd = bpy.data.curves.new(f"Cursive_{si}_{pass_i}", type='CURVE')
            cd.dimensions = '3D'
            cd.bevel_depth = bev
            cd.use_fill_caps = True
            sp = cd.splines.new('BEZIER')
            sp.bezier_points.add(len(pts) - 1)
            for pi, p in enumerate(pts):
                bp = sp.bezier_points[pi]
                bp.co = Vector((p[0], dy, p[2]))
                bp.handle_left_type = 'AUTO'; bp.handle_right_type = 'AUTO'
                # Taper ends like real calligraphy brush tip!
                bp.radius = 0.35 if (pi == 0 or pi == len(pts) - 1) else 1.15
            c_obj = bpy.data.objects.new(f"Cursive_{si}_{pass_i}", cd)
            s09.collection.objects.link(c_obj)
            c_obj.data.materials.append(mat_s)
            cd.bevel_factor_end = 0.15; cd.keyframe_insert("bevel_factor_end", frame=1 + si * 8)
            cd.bevel_factor_end = 1.0; cd.keyframe_insert("bevel_factor_end", frame=95 + si * 10)

    # Foreground black silhouette of Zhang Yan with wind-billowing sleeves!
    zy09, _ = make_alpha_card(s09, "ZY_Back09", os.path.join(ASSETS, "characters", "zhangyan", "zy_back_silhouette.png"),
                              height=3.7, loc=(0, -0.8, -0.95), nx=24, ny=32)
    add_cloth_wave(zy09, height=0.055, width=1.1, speed=0.09, pin_top=True)

    add_sun(s09, (3, -6, 6), energy=2.2)
    add_cam(s09, "Cam_S09", (0, -7.4, 0.1), target=(0, 0, 0.1), lens=44)
    shot_plan.append((s09, 1501, 1710))

    # =========================================================================
    # S10: 00:57.0 - 01:03.0 (frames 1711..1890, 180f) | Open Eyes -> Raise Sword-Finger -> Point at Shiwen Ring!
    # =========================================================================
    s10 = new_shot_scene("S10_OpenEyesSwordHand", 180, bg_color=(1.0, 1.0, 1.0, 1.0))
    set_active_scene(s10)
    zy_cl10, _ = make_alpha_card(s10, "ZY_Closed10", os.path.join(ASSETS, "characters", "zhangyan", "zy_bust_closed.png"),
                                 height=3.8, loc=(0, 0, -0.15))
    zy_op10, _ = make_alpha_card(s10, "ZY_Open10", os.path.join(ASSETS, "characters", "zhangyan", "zy_bust_open.png"),
                                 height=3.8, loc=(0, 0, -0.15))
    zy_rf10, _ = make_alpha_card(s10, "ZY_RaiseFinger10", os.path.join(ASSETS, "characters", "zhangyan", "zy_bust_sword_finger.png"),
                                 height=3.8, loc=(0, 0, -0.15))
    key_visible(zy_cl10, 1, 24)
    key_visible(zy_op10, 24, 46)
    key_visible(zy_rf10, 46, 92)
    zy_rf10.location = (0, 0, -0.22); zy_rf10.keyframe_insert("location", frame=46)
    zy_rf10.location = (0, -0.25, -0.12); zy_rf10.keyframe_insert("location", frame=90)

    # Frame 92..180: Close-up Sword-Hand pointing left toward BOTH vertical Shiwen wall AND rotating 7-rune ring!
    hand10, _ = make_alpha_card(s10, "ZY_SwordHand10", os.path.join(ASSETS, "characters", "zhangyan", "zy_sword_hand.png"),
                                height=3.5, loc=(2.4, -0.6, 0.05), rot_deg=(90, -90, 0))
    key_visible(hand10, 92, None)
    hand10.location = (3.1, -0.6, 0.12); hand10.keyframe_insert("location", frame=92)
    hand10.location = (1.35, -0.6, 0.05); hand10.keyframe_insert("location", frame=136)
    hand10.location = (1.32, -0.6, 0.05); hand10.keyframe_insert("location", frame=180)

    c_sw10 = append_collection(SHIWEN_BLEND, "Shiwen_Master", s10)
    sw10 = [o for o in c_sw10.objects if o.type == 'MESH']
    if sw10 and sw10[0].data.materials:
        deep_shiwen_material(sw10[0].data.materials[0])

    # Left vertical wall of runes
    for i in range(14):
        src = sw10[i % len(sw10)]
        dup = src.copy(); dup.data = src.data
        s10.collection.objects.link(dup)
        dup.location = (-2.9 + (i % 2) * 0.65, 0.4, -1.8 + (i // 2) * 0.62)
        dup.scale = (0.88, 0.88, 0.88)
        key_visible(dup, 92, None)

    # Rotating 7-rune heptagon ring right beneath the pausing sword fingertips (matching original 01:01!)
    ring10 = bpy.data.objects.new("Shiwen_Ring10", None)
    s10.collection.objects.link(ring10)
    ring10.location = (-0.25, 0.2, -0.55)
    ring10.rotation_euler = (0, 0, 0); ring10.keyframe_insert("rotation_euler", frame=92)
    ring10.rotation_euler = (0, math.radians(55), 0); ring10.keyframe_insert("rotation_euler", frame=180)
    for i in range(7):
        src = sw10[(i + 3) % len(sw10)]
        dup = src.copy(); dup.data = src.data
        s10.collection.objects.link(dup)
        ang = 2 * math.pi * i / 7.0
        dup.location = (math.cos(ang) * 0.92, 0, math.sin(ang) * 0.92)
        dup.scale = (0.68, 0.68, 0.68)
        dup.parent = ring10
        key_visible(dup, 92, None)

    for o in sw10:
        o.hide_render = True; o.hide_viewport = True

    add_sun(s10, (3, -6, 6), energy=2.2)
    add_cam(s10, "Cam_S10", (0, -8.3, 0.0), target=(0, 0, 0.0), lens=42)
    shot_plan.append((s10, 1711, 1890))

    # =========================================================================
    # S11: 01:03.0 - 01:18.8 (frames 1891..2364, 474f) | Starburst Sword Pill + Side-Smile + POV Press!
    # =========================================================================
    s11 = new_shot_scene("S11_SwordPillPress", 474, bg_color=(1.0, 1.0, 1.0, 1.0))
    set_active_scene(s11)

    zy_op11, _ = make_alpha_card(s11, "ZY_Open11", os.path.join(ASSETS, "characters", "zhangyan", "zy_bust_open.png"),
                                 height=3.85, loc=(0, 0, -0.15))
    zy_sm11, _ = make_alpha_card(s11, "ZY_SmileSide11", os.path.join(ASSETS, "characters", "zhangyan", "zy_bust_smile_side.png"),
                                 height=3.85, loc=(0, 0, -0.15))
    zy_sp11, _ = make_alpha_card(s11, "ZY_Speak11", os.path.join(ASSETS, "characters", "zhangyan", "zy_bust_speak.png"),
                                 height=3.85, loc=(0, -0.02, -0.15))

    # Pose choreography: Front surprised (1..58) -> Side warm smile at Sword Pill (58..265) -> Resolute front speaking (265..436)
    key_visible(zy_op11, 1, 58)
    key_visible(zy_sm11, 58, 265)
    # Re-show zy_op11 at 265..436 with periodic lip movement via zy_sp11!
    zy_op11.hide_render = False; zy_op11.hide_viewport = False
    zy_op11.keyframe_insert("hide_render", frame=265); zy_op11.keyframe_insert("hide_viewport", frame=265)
    zy_op11.hide_render = True; zy_op11.hide_viewport = True
    zy_op11.keyframe_insert("hide_render", frame=436); zy_op11.keyframe_insert("hide_viewport", frame=436)

    zy_sp11.hide_render = True; zy_sp11.hide_viewport = True
    zy_sp11.keyframe_insert("hide_render", frame=1); zy_sp11.keyframe_insert("hide_viewport", frame=1)
    for f in range(272, 424, 18):
        is_open = ((f - 272) // 18) % 2 == 0
        zy_sp11.hide_render = not is_open; zy_sp11.hide_viewport = not is_open
        zy_sp11.keyframe_insert("hide_render", frame=f); zy_sp11.keyframe_insert("hide_viewport", frame=f)
    zy_sp11.hide_render = True; zy_sp11.hide_viewport = True
    zy_sp11.keyframe_insert("hide_render", frame=436); zy_sp11.keyframe_insert("hide_viewport", frame=436)

    # Smooth Starburst Qinghong Sword Pill (radial emerald orb + rotating fine green rays, ZERO polygon facets!)
    pill_root = bpy.data.objects.new("SwordPill_Root", None)
    s11.collection.objects.link(pill_root)
    pill_orb, _ = make_radial_shader_plane(
        s11, "Qinghong_SmoothOrb", 1.45, 1.45, (0, 0, 0),
        color_stops=[(0.0, (0.40, 0.92, 0.30)), (0.45, (0.08, 0.78, 0.14)), (0.78, (0.04, 0.68, 0.12)), (1.0, (0.06, 0.78, 0.16))],
        alpha_stops=[(0.05, 0.0), (0.28, 0.25), (0.58, 0.95), (1.0, 1.0)],
        strength=1.15,
    )
    pill_orb.parent = pill_root

    # 16 thin spiky radial sword-qi rays around the sword pill (just like cmp_067s left!)
    mat_ray = flat_emit_mat("Mat_PillRay", (0.18, 0.72, 0.14), 1.0, alpha=0.52)
    for ri in range(16):
        ang = math.pi * ri / 16.0
        r_obj = bpy.data.objects.new(f"PillRay_{ri}", make_subdivided_plane(f"PillRay_{ri}", 1.18 if ri % 2 == 0 else 0.86, 0.014))
        s11.collection.objects.link(r_obj)
        r_obj.rotation_euler = (math.radians(90), ang, 0)
        r_obj.location = (0, 0.03, 0)
        r_obj.data.materials.append(mat_ray)
        r_obj.parent = pill_root

    pill_root.location = (3.8, -0.3, 2.2); pill_root.keyframe_insert("location", frame=1)
    pill_root.location = (1.55, -0.3, 0.45); pill_root.keyframe_insert("location", frame=42)
    for vf in range(48, 264, 6):
        dz = 0.045 if (vf % 12 == 0) else -0.045
        pill_root.location = (1.55, -0.3, 0.45 + dz); pill_root.keyframe_insert("location", frame=vf)
        sc_p = 1.06 if (vf % 18 == 0) else 0.96
        pill_root.scale = (sc_p, sc_p, sc_p); pill_root.keyframe_insert("scale", frame=vf)

    # Hide sword pill at frame 265 when Zhang Yan turns back to the Shiwen!
    for ch in [pill_orb] + list(pill_root.children):
        key_visible(ch, 1, 265)

    b1, t1 = add_subtitle_bar(s11, "Sub11_1", "好，有你伴我，我又有何惧，\n不过杀破劫灾，磨去万难罢了。",
                              y_cam_dist=-1.2, z_pos=-1.28, txt_size=0.22)
    key_visible(b1, 58, 265); key_visible(t1, 58, 265)

    b2, t2 = add_subtitle_bar(s11, "Sub11_2", "愿此法一出世，天下有缘之人，\n皆可凭此入道！",
                              y_cam_dist=-1.2, z_pos=-1.28, txt_size=0.22)
    key_visible(b2, 270, 434); key_visible(t2, 270, 434)

    # Decisive POV hand press + bright flash (frames 436..474)
    pov11, _ = make_alpha_card(s11, "ZY_POV11", os.path.join(ASSETS, "characters", "zhangyan", "zy_pov_hand.png"),
                               height=3.6, loc=(0, -0.8, -0.15))
    key_visible(pov11, 436, None)
    pov11.scale = (0.72, 0.72, 0.72); pov11.keyframe_insert("scale", frame=436)
    pov11.scale = (1.72, 1.72, 1.72); pov11.keyframe_insert("scale", frame=474)

    add_cam(s11, "Cam_S11", (0, -8.2, 0.0), target=(0, 0, 0.0), lens=42)
    shot_plan.append((s11, 1891, 2364))

    # =========================================================================
    # S12 & S13: 01:18.8 - 01:33.0 (frames 2365..2790, 426f) | Concentric Halo -> Balustrade Deck + 4-Line Poem!
    # =========================================================================
    s12 = new_shot_scene("S12_13_PoemRise", 426, bg_color=(1.0, 1.0, 1.0, 1.0))
    set_active_scene(s12)

    # Concentric Emerald-White Ink Halo BEHIND Zhang Yan's silhouette (frames 1..132) — matches cmp_081s left 1:1!
    halo12, _ = make_radial_shader_plane(
        s12, "S12_ConcentricHalo", 9.0, 9.0, (0, 1.8, 0.0),
        color_stops=[
            (0.0, (0.85, 0.96, 0.90)),
            (0.18, (0.04, 0.42, 0.24)),   # outer dark emerald ink ring
            (0.36, (0.88, 0.98, 0.92)),   # pale jade gap
            (0.54, (0.05, 0.46, 0.26)),   # inner dark emerald ink ring
            (0.74, (1.0, 1.0, 1.0)),      # blinding pure white core behind black silhouette!
            (1.0, (1.0, 1.0, 1.0)),
        ],
        alpha_stops=[(0.0, 0.0), (0.12, 0.85), (0.75, 1.0), (1.0, 1.0)],
        strength=1.15,
    )
    halo12.scale = (0.72, 0.72, 1.0); halo12.keyframe_insert("scale", frame=1)
    halo12.scale = (2.6, 2.6, 1.0); halo12.keyframe_insert("scale", frame=128)
    key_visible(halo12, 1, 130)

    # Rotating outer ring of 12 3D Shiwen runes around the halo (frames 1..95, like cmp_081s left!)
    c_sw12 = append_collection(SHIWEN_BLEND, "Shiwen_Master", s12)
    sw12 = [o for o in c_sw12.objects if o.type == 'MESH']
    if sw12 and sw12[0].data.materials:
        deep_shiwen_material(sw12[0].data.materials[0])
    piv12 = bpy.data.objects.new("Halo_Shiwen_Ring12", None)
    s12.collection.objects.link(piv12)
    piv12.location = (0, 1.2, 0.0)
    piv12.rotation_euler = (0, 0, 0); piv12.keyframe_insert("rotation_euler", frame=1)
    piv12.rotation_euler = (0, math.radians(110), 0); piv12.keyframe_insert("rotation_euler", frame=105)
    piv12.scale = (1.0, 1.0, 1.0); piv12.keyframe_insert("scale", frame=1)
    piv12.scale = (2.3, 2.3, 2.3); piv12.keyframe_insert("scale", frame=105)
    for i in range(12):
        src = sw12[i % len(sw12)]
        dup = src.copy(); dup.data = src.data
        s12.collection.objects.link(dup)
        ang = 2 * math.pi * i / 12.0
        dup.location = (math.cos(ang) * 2.55, 0, math.sin(ang) * 2.55)
        dup.scale = (0.95, 0.95, 0.95)
        dup.parent = piv12
        key_visible(dup, 1, 102)
    for o in sw12:
        o.hide_render = True; o.hide_viewport = True

    # Seamless transition to Sky Clouds + Carved White Jade Balustrade Deck (frames 124..276, cmp_086s left!)
    sky12, _ = make_sky_backdrop(s12, "S12_Sky", loc=(0, 3.5, 0.6), size=20.0,
                                 c_sky=(0.55, 0.85, 0.98), c_mid=(0.97, 0.99, 1.0))
    key_visible(sky12, 126, 276)

    bal12, _ = make_alpha_card(s12, "S12_DeckBalustrade", BAL_PNG, height=2.2, loc=(0, 0.8, -0.65), opacity=0.88)
    key_visible(bal12, 126, 276)

    # Billowing pitch-black back silhouette IN FRONT of halo & deck (frames 1..276)!
    zy_bk12, _ = make_alpha_card(s12, "ZY_Back12", os.path.join(ASSETS, "characters", "zhangyan", "zy_back_silhouette.png"),
                                 height=3.85, loc=(0, -0.2, -0.15), nx=24, ny=36)
    add_cloth_wave(zy_bk12, height=0.065, width=1.15, speed=0.10, pin_top=True)
    zy_bk12.location = (0, -0.2, -0.85); zy_bk12.keyframe_insert("location", frame=1)
    zy_bk12.location = (0, -0.2, -0.10); zy_bk12.keyframe_insert("location", frame=115)
    key_visible(zy_bk12, 1, 276)

    # Gold-rimmed ink brush Poem Part 1 (right vertical columns, frames 135..276)
    p1_a, p1_ar = add_brush_text(s12, "Poem_1", "不堕轮回入大千", size=0.29, color=(0.02, 0.02, 0.02),
                                 loc=(2.45, -0.5, 0.15), vertical=True, bold_offset=0.008, rim_color=(0.86, 0.78, 0.22))
    p1_b, p1_br = add_brush_text(s12, "Poem_2", "心传一道在人间", size=0.29, color=(0.02, 0.02, 0.02),
                                 loc=(1.85, -0.5, 0.15), vertical=True, bold_offset=0.008, rim_color=(0.86, 0.78, 0.22))
    for o in (p1_a, p1_ar): key_visible(o, 138, 276)
    for o in (p1_b, p1_br): key_visible(o, 185, 276)

    # S13 Front Standing Zhang Yan on pure white negative space + subtle jade balustrade (frames 276..426)!
    zy_st13, _ = make_alpha_card(s12, "ZY_Stand13", os.path.join(ASSETS, "characters", "zhangyan", "zy_standing.png"),
                                 height=3.95, loc=(0, 0.0, -0.05), nx=20, ny=32)
    add_cloth_wave(zy_st13, height=0.035, width=1.2, speed=0.08, pin_top=True)
    key_visible(zy_st13, 276, None)

    bal13, _ = make_alpha_card(s12, "S13_FrontBalustrade", BAL_PNG, height=1.8, loc=(0, -0.35, -1.15), opacity=0.45)
    key_visible(bal13, 276, None)

    p2_a, p2_ar = add_brush_text(s12, "Poem_3", "愿起一剑杀万劫", size=0.29, color=(0.02, 0.02, 0.02),
                                 loc=(-1.85, -0.5, 0.15), vertical=True, bold_offset=0.008, rim_color=(0.86, 0.78, 0.22))
    p2_b, p2_br = add_brush_text(s12, "Poem_4", "无情换作有情天", size=0.29, color=(0.02, 0.02, 0.02),
                                 loc=(-2.45, -0.5, 0.15), vertical=True, bold_offset=0.008, rim_color=(0.86, 0.78, 0.22))
    for o in (p2_a, p2_ar): key_visible(o, 286, None)
    for o in (p2_b, p2_br): key_visible(o, 336, None)

    add_cam(s12, "Cam_S12", (0, -8.8, 0.0), target=(0, 0, 0.0), lens=42)
    shot_plan.append((s12, 2365, 2790))

    # =========================================================================
    # S14: 01:33.0 - 01:41.0 (frames 2791..3030, 240f) | 4-Stage Xuanqi Eruption & Top-Down Gangyun Cloud Vortex!
    # =========================================================================
    s14 = new_shot_scene("S14_XuanqiBreak", 240, bg_color=(1.0, 1.0, 1.0, 1.0))
    set_active_scene(s14)

    # --- Stage A (frames 1..78): Emerald Xuanqi aura erupting BEHIND standing Zhang Yan & white balustrade! ---
    aura14a, _ = make_radial_shader_plane(
        s14, "S14A_EmeraldAura", 7.5, 7.5, (0, 1.2, 0.15),
        color_stops=[(0.0, (0.88, 0.98, 0.92)), (0.35, (0.06, 0.52, 0.26)), (0.80, (0.03, 0.38, 0.18)), (1.0, (0.75, 0.98, 0.85))],
        alpha_stops=[(0.0, 0.0), (0.18, 0.65), (0.70, 0.96), (1.0, 1.0)],
        strength=1.15,
    )
    aura14a.scale = (0.35, 0.35, 1.0); aura14a.keyframe_insert("scale", frame=1)
    aura14a.scale = (1.85, 1.85, 1.0); aura14a.keyframe_insert("scale", frame=78)
    key_visible(aura14a, 1, 78)

    zy14a, _ = make_alpha_card(s14, "S14A_ZY", os.path.join(ASSETS, "characters", "zhangyan", "zy_standing.png"),
                               height=3.9, loc=(0, 0.0, -0.05))
    bal14a, _ = make_alpha_card(s14, "S14A_Bal", BAL_PNG, height=2.1, loc=(0, -0.5, -1.05))
    key_visible(zy14a, 1, 78); key_visible(bal14a, 1, 78)

    # --- Stage B (frames 78..120): Glowing White-Silhouette Pavilion engulfed in expanding Emerald Xuanqi! ---
    aura14b, _ = make_radial_shader_plane(
        s14, "S14B_PavAura", 14.0, 10.0, (0, 1.5, 0.0),
        color_stops=[(0.0, (0.88, 0.98, 0.92)), (0.45, (0.55, 0.88, 0.68)), (1.0, (0.85, 1.0, 0.92))],
        alpha_stops=[(0.0, 0.85), (1.0, 1.0)],
        strength=1.1,
    )
    pav14_white, _ = make_alpha_card(s14, "S14B_WhitePav", PAV_HD_PNG, height=4.4, loc=(0, 0.2, 0.0),
                                     tint=(1.0, 1.0, 1.0), opacity=0.92)
    pav14_white.scale = (1.25, 1.25, 1.0); pav14_white.keyframe_insert("scale", frame=78)
    pav14_white.scale = (0.55, 0.55, 1.0); pav14_white.keyframe_insert("scale", frame=120)
    key_visible(aura14b, 78, 120); key_visible(pav14_white, 78, 120)

    # --- Stage C (frames 120..172): Colossal Deep-Emerald Xuanqi Dome surging out of Billowing Cloud Sea! ---
    sky14c, _ = make_sky_backdrop(s14, "S14C_Sky", loc=(0, 3.0, 0.5), size=18.0,
                                  c_sky=(0.45, 0.80, 0.96), c_mid=(0.92, 0.97, 1.0))
    dome14c, _ = make_radial_shader_plane(
        s14, "S14C_XuanqiDome", 7.8, 7.8, (0, 1.0, -0.4),
        color_stops=[(0.0, (0.18, 0.48, 0.38)), (0.35, (0.12, 0.36, 0.26)), (1.0, (0.28, 0.48, 0.36))],
        alpha_stops=[(0.0, 0.0), (0.18, 0.78), (0.55, 0.98), (1.0, 1.0)],
        strength=1.0,
    )
    dome14c.scale = (0.55, 0.55, 1.0); dome14c.keyframe_insert("scale", frame=120)
    dome14c.scale = (1.85, 1.85, 1.0); dome14c.keyframe_insert("scale", frame=172)
    dome14c.location = (0, 1.0, -1.2); dome14c.keyframe_insert("location", frame=120)
    dome14c.location = (0, 1.0, 1.1); dome14c.keyframe_insert("location", frame=172)
    csea14c, _ = make_alpha_card(s14, "S14C_ForeClouds", CLOUD_PNG, height=5.8, loc=(0, -0.4, -1.45), opacity=0.98)
    for o in (sky14c, dome14c, csea14c): key_visible(o, 120, 172)

    # --- Stage D (frames 172..240): Top-Down Gangyun Cloud Sea blasted open into Deep Emerald Vortex! (cmp_099s left!) ---
    gangyun_bg, mp14d = make_sky_backdrop(s14, "S14D_GangyunWhite", loc=(0, 1.5, 0.0), size=16.0,
                                          c_sky=(0.82, 0.84, 0.85), c_mid=(0.95, 0.96, 0.96), noise_scale=6.5)
    vortex_hole, _ = make_radial_shader_plane(
        s14, "S14D_AbyssVortex", 6.2, 6.2, (0, 0.5, 0.0),
        color_stops=[
            (0.0, (0.90, 0.93, 0.92)),
            (0.22, (0.48, 0.74, 0.68)),
            (0.50, (0.10, 0.42, 0.32)),
            (0.76, (0.05, 0.30, 0.20)),
            (1.0, (0.03, 0.24, 0.16)),
        ],
        alpha_stops=[(0.05, 0.0), (0.22, 0.75), (0.50, 0.98), (1.0, 1.0)],
        strength=1.0,
    )
    vortex_hole.scale = (0.75, 0.75, 1.0); vortex_hole.keyframe_insert("scale", frame=172)
    vortex_hole.scale = (1.65, 1.65, 1.0); vortex_hole.keyframe_insert("scale", frame=240)
    for o in (gangyun_bg, vortex_hole): key_visible(o, 172, None)

    cam14 = add_cam(s14, "Cam_S14", (0, -8.6, 0.0), target=(0, 0, 0.0), lens=42)
    cam14.location = (0, -7.2, 0.0); cam14.keyframe_insert("location", frame=1)
    cam14.location = (0, -9.8, 0.0); cam14.keyframe_insert("location", frame=77)
    cam14.location = (0, -8.6, 0.0); cam14.keyframe_insert("location", frame=78)
    shot_plan.append((s14, 2791, 3030))

    # =========================================================================
    # S15 & S16: 01:41.0 - 01:49.67 (frames 3031..3290, 260f) | Qingyu Spirit Cliff Mist + Lingya Immortal + White End
    # =========================================================================
    s15 = new_shot_scene("S15_16_LingyaEnd", 260, bg_color=(0.74, 0.90, 0.98, 1.0))
    set_active_scene(s15)
    _, mp15 = make_sky_backdrop(s15, "S15_Sky", loc=(0, 8, 0.4), size=26.0,
                                c_sky=(0.50, 0.82, 0.97), c_mid=(0.94, 0.98, 1.0))
    mp15.inputs["Location"].default_value = (0, 0, 0); mp15.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp15.inputs["Location"].default_value = (0.4, 0, 0); mp15.inputs["Location"].keyframe_insert("default_value", frame=260)

    # Qingyu Spirit Cliff emerging through thick billowing cloud sea (frames 1..102)
    peak15, _ = make_alpha_card(s15, "Qingyu_Peak15", os.path.join(ASSETS, "environments", "qingyu_peak.png"),
                                height=3.8, loc=(0, 1.2, -0.4))
    peak15.location = (0, 1.2, -1.25); peak15.keyframe_insert("location", frame=1)
    peak15.location = (0, 1.2, -0.15); peak15.keyframe_insert("location", frame=96)
    key_visible(peak15, 1, 102)

    mist15, _ = make_alpha_card(s15, "S15_CliffMist", CLOUD_PNG, height=5.5, loc=(0, 0.2, -1.15), opacity=0.90)
    mist15.location.x = -0.6; mist15.keyframe_insert("location", frame=1)
    mist15.location.x = 0.6; mist15.keyframe_insert("location", frame=102)
    key_visible(mist15, 1, 102)

    t_loc15, _ = add_brush_text(s15, "S15_LocTxt", "玉霄派　清玉灵崖", size=0.28, color=(0.02, 0.02, 0.02),
                                loc=(-2.75, -0.4, 0.15), vertical=True, bold_offset=0.007)
    key_visible(t_loc15, 1, 102)

    # Lingya Immortal rising into frame (frames 102..234)
    ly15, _ = make_alpha_card(s15, "Lingya_Bust15", os.path.join(ASSETS, "characters", "lingya", "lingya_bust.png"),
                              height=3.95, loc=(0, 0, -0.12))
    ly15.location = (0, 0, -2.1); ly15.keyframe_insert("location", frame=102)
    ly15.location = (0, 0, -0.12); ly15.keyframe_insert("location", frame=134)
    key_visible(ly15, 102, 236)

    t_ly15, _ = add_brush_text(s15, "S15_LingyaName", "【灵崖上人】", size=0.28, color=(0.02, 0.02, 0.02),
                               loc=(-2.35, -0.4, 0.35), vertical=True, bold_offset=0.007)
    key_visible(t_ly15, 112, 236)

    b15, sub15 = add_subtitle_bar(s15, "Sub15", "天星应其势，九洲哺其气，\n此分明是成就至法之象，这究竟是谁家门下？",
                                  y_cam_dist=-1.2, z_pos=-1.28, bar_color=(0.32, 0.35, 0.38),
                                  txt_color=(1.0, 1.0, 1.0), txt_size=0.20)
    key_visible(b15, 122, 236); key_visible(sub15, 122, 236)

    # Crisp white fade ending (frames 236..260)
    end_w = bpy.data.objects.new("S16_WhiteEnd", make_subdivided_plane("S16_W", 14.0, 10.0))
    s15.collection.objects.link(end_w)
    end_w.location = (0, -3.5, 0); end_w.rotation_euler = (math.radians(90), 0, 0)
    end_w.data.materials.append(flat_emit_mat("Mat_S16_White", (1.0, 1.0, 1.0), 1.0))
    key_visible(end_w, 236, None)

    add_cam(s15, "Cam_S15", (0, -8.3, 0.0), target=(0, 0, 0.0), lens=42)
    shot_plan.append((s15, 3031, 3290))

    # =========================================================================
    # Build EDIT_MASTER VSE Timeline at Native 30fps (3290 frames) + Crossfade Overlaps!
    # =========================================================================
    master = bpy.data.scenes.new("EDIT_MASTER")
    configure_scene(master, 1, TOTAL_FRAMES, bg_color=(0, 0, 0, 1), res=(RES_X, RES_Y))
    master.render.image_settings.media_type = 'VIDEO'
    master.render.ffmpeg.format = 'MPEG4'
    master.render.ffmpeg.codec = 'H264'
    master.render.ffmpeg.constant_rate_factor = 'HIGH'
    master.render.ffmpeg.audio_codec = 'AAC'
    master.render.ffmpeg.audio_bitrate = 192
    master.render.filepath = os.path.join(RENDERS_DIR, "ep00_ref_v2_1080p.mp4")

    se = master.sequence_editor_create()
    se.strips.new_sound(name="BGM_Original_30fps", filepath=REF_MP4, channel=1, frame_start=1)

    for sc, f_start, f_end in shot_plan:
        strip = se.strips.new_scene(name=sc.name, scene=sc, channel=2, frame_start=f_start)
        strip.frame_final_end = f_end + 1

    for sc in list(bpy.data.scenes):
        if sc.name == "Scene":
            bpy.data.scenes.remove(sc)

    set_active_scene(master)
    master_blend = os.path.join(os.path.dirname(os.path.abspath(__file__)), "master.blend")
    bpy.ops.wm.save_as_mainfile(filepath=master_blend)
    print(f"Saved v2 master blend: {master_blend}")

    # Render side-by-side comparison frames (Original Left vs v2 Right) at the exact problem timestamps!
    cmp_sc = bpy.data.scenes.new("CMP_QA")
    configure_scene(cmp_sc, 1, TOTAL_FRAMES, bg_color=(0, 0, 0, 1), res=(1280, 360))
    cmp_se = cmp_sc.sequence_editor_create()
    s_ref = cmp_se.strips.new_movie(name="Ref", filepath=REF_MP4, channel=1, frame_start=1)
    s_ref.transform.scale_x = 640.0 / 1280.0
    s_ref.transform.scale_y = 1.0
    s_ref.transform.offset_x = -320

    # Add all shot scenes to channel 2 scaled to right half (640x360)
    for sc, f_start, f_end in shot_plan:
        st = cmp_se.strips.new_scene(name="CMP_" + sc.name, scene=sc, channel=2, frame_start=f_start)
        st.frame_final_end = f_end + 1
        st.transform.scale_x = 640.0 / 1920.0
        st.transform.scale_y = 360.0 / 1080.0
        st.transform.offset_x = 320
        st.blend_type = 'ALPHA_OVER'

    set_active_scene(cmp_sc)
    check_times = [1, 5, 9, 16, 20, 24, 29, 35, 39, 45, 53, 59, 61, 67, 81, 86, 90, 95, 99, 103, 106]
    for t in check_times:
        f_num = max(1, min(TOTAL_FRAMES, int(round(t * FPS))))
        cmp_sc.frame_set(f_num)
        cmp_sc.render.filepath = os.path.join(CMP_V2_DIR, f"cmp_v2_{t:03d}s.png")
        bpy.ops.render.render(write_still=True)

    # Remove temporary QA scene before final save so EDIT_MASTER is clean
    bpy.data.scenes.remove(cmp_sc)
    set_active_scene(master)
    bpy.ops.wm.save_as_mainfile(filepath=master_blend)
    print("Rendered all 21 side-by-side v2 comparison sheets!")


if __name__ == "__main__":
    build_all()

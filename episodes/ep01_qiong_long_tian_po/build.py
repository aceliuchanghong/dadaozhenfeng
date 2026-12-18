"""
Stage 4: Target Video Production —《大道爭鋒》第五章《穹隆天破問道來》& 第六章《玄聲一震顯正宗》
- Specs: 1920x1080 (16:9), 30fps, 3290 frames (109.67s), synced to BGM《日出峨眉》
- Fonts: Traditional Chinese calligraphy from C:\\Users\\Administrator\\project\\font_zh_tc
  * 【華康龍門石碑】DFLungMenStd-W9(1).otf (Monumental Stele Titles / Thunderous Name Reveal)
  * 王漢宗中行書繁.ttf (Flowing Running Brush Chapter & Callouts)
  * 37华康正颜楷体W5.TTF (Crisp Dignified Traditional Chinese Dialogue Subtitles)
- Reuses Stage 2/3 Asset Library + Stage 4 HD Ink-Line Assets (Zero low-poly 3D blocks!)
"""
import os
import math
import random
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Euler

ROOT = r"c:\Users\Administrator\project\dadaozhenfeng"
ASSETS = os.path.join(ROOT, "assets")
REF_MP4 = os.path.join(ROOT, "reference", "【仙侠动画】《大道争锋》愿起一剑杀万劫 ，无情换作有情天.mp4")
RENDERS_DIR = os.path.join(ROOT, "renders")
KF4_DIR = os.path.join(RENDERS_DIR, "stage4_keyframes")

FONT_ROOT = r"C:\Users\Administrator\project\font_zh_tc"
FONT_STELE_PATH = os.path.join(FONT_ROOT, "书法体", "【華康龍門石碑】DFLungMenStd-W9(1).otf")
FONT_XING_PATH = os.path.join(FONT_ROOT, "书法体", "王漢宗中行書繁.ttf")
FONT_KAI_PATH = os.path.join(FONT_ROOT, "楷体", "37华康正颜楷体W5.TTF")

os.makedirs(RENDERS_DIR, exist_ok=True)
os.makedirs(KF4_DIR, exist_ok=True)

FPS = 30
TOTAL_FRAMES = 3290
RES_X = 1920
RES_Y = 1080
LOADED_FONTS = {}


def polish_luozhan_outer_robe():
    """Ensure Luozhan Daozun's outer white robe is deep regal purple so it stands out on light sky backgrounds."""
    p = os.path.join(ASSETS, "characters", "luozhan", "luozhan_bust.png")
    img = bpy.data.images.load(p, check_existing=False)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4)).copy()
    bpy.data.images.remove(img)
    r, g, b, a = px[:, :, 0], px[:, :, 1], px[:, :, 2], px[:, :, 3]
    y_grid = np.linspace(0.0, 1.0, h)[:, None]
    # Outer white robe pixels lie in bottom 40% (y_grid < 0.40) with high luminance & neutral chroma
    white_robe = (a > 0.5) & (y_grid < 0.40) & (r > 0.85) & (g > 0.85) & (b > 0.85)
    px[:, :, 0] = np.where(white_robe, 0.16, r)
    px[:, :, 1] = np.where(white_robe, 0.09, g)
    px[:, :, 2] = np.where(white_robe, 0.28, b)
    out = bpy.data.images.new("lz_fix", width=w, height=h, alpha=True)
    out.pixels[:] = px.ravel()
    out.filepath_raw = p
    out.file_format = 'PNG'
    out.save()
    bpy.data.images.remove(out)


def get_font(style="stele"):
    paths = {"stele": FONT_STELE_PATH, "xing": FONT_XING_PATH, "kai": FONT_KAI_PATH}
    fp = paths.get(style, FONT_STELE_PATH)
    if style not in LOADED_FONTS or LOADED_FONTS[style].name not in bpy.data.fonts:
        LOADED_FONTS[style] = bpy.data.fonts.load(fp, check_existing=True)
    return LOADED_FONTS[style]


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


def add_cam_shake(cam, frame_start, frame_end, amp=0.18, seed=7):
    rng = random.Random(seed)
    base_loc = cam.location.copy()
    cam.keyframe_insert("location", frame=max(1, frame_start - 1))
    for f in range(frame_start, frame_end + 1, 2):
        decay = 1.0 - (f - frame_start) / max(1, (frame_end - frame_start + 1))
        cam.location = (
            base_loc.x + rng.uniform(-amp, amp) * decay,
            base_loc.y,
            base_loc.z + rng.uniform(-amp, amp) * decay,
        )
        cam.keyframe_insert("location", frame=f)
    cam.location = base_loc
    cam.keyframe_insert("location", frame=frame_end + 2)


def add_sun(scene, loc=(6, -10, 10), energy=2.4):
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


def make_alpha_card(scene, name, img_path, height=3.6, loc=(0, 0, 0), rot_deg=(90, 0, 0),
                    nx=1, ny=1, opacity=1.0, tint=None, flip_x=False):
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

    math_mul = nt.nodes.new("ShaderNodeMath")
    math_mul.name = "OpacityMul"
    math_mul.operation = 'MULTIPLY'
    math_mul.inputs[1].default_value = opacity
    nt.links.new(tex.outputs["Alpha"], math_mul.inputs[0])
    nt.links.new(math_mul.outputs["Value"], mix.inputs["Fac"])

    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    obj.data.materials.append(mat)
    return obj, mat


def add_cloth_wave(obj, height=0.06, width=1.2, speed=0.09, pin_top=True):
    if pin_top:
        vg = obj.vertex_groups.new(name="RobeFlow")
        ys = [v.co.y for v in obj.data.vertices]
        y_min, y_max = min(ys), max(ys)
        span = max(y_max - y_min, 1e-4)
        for v in obj.data.vertices:
            norm_top = (y_max - v.co.y) / span
            w = max(0.0, min(1.0, (norm_top - 0.32) / 0.55))
            if w > 0.001:
                vg.add([v.index], w, 'REPLACE')
    mod = obj.modifiers.new("InkWave", type='WAVE')
    mod.use_normal = False; mod.use_x = True; mod.use_y = False; mod.use_cyclic = True
    mod.height = height; mod.width = width; mod.narrowness = 1.5; mod.speed = speed
    if pin_top:
        mod.vertex_group = "RobeFlow"
    return mod


def add_tc_text(scene, name, body, size=0.34, color=(0.02, 0.02, 0.02), loc=(0, 0, 0),
                align_x='CENTER', align_y='CENTER', vertical=False, line_spacing=0.95,
                font_style="stele", bold_offset=0.002, rim_color=None):
    """Traditional Chinese Calligraphy Text with automatic vertical bracket mapping & optional golden-ink rim."""
    if vertical:
        rep = {"《": "︽", "》": "︾", "【": "︻", "】": "︼", "「": "﹁", "」": "﹂"}
        body = "\n".join([rep.get(ch, ch) for ch in body])

    def _make_one(subname, col, off, dy, extr):
        td = bpy.data.curves.new(name=subname + "_Curve", type='FONT')
        td.body = body
        td.font = get_font(font_style)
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

    main_obj = _make_one(name, color, bold_offset, 0.0, 0.0)
    if rim_color is not None:
        rim_obj = _make_one(name + "_Rim", rim_color, bold_offset + 0.007, 0.0, 0.0)
        rim_obj.parent = main_obj
        # In main_obj local coords (rot_x=+90deg), local -Z is +World Y (behind main text, away from camera!)
        rim_obj.location = (0.015, -0.015, -0.06)
        rim_obj.rotation_euler = (0, 0, 0)
        return main_obj, rim_obj
    return main_obj, None


def add_subtitle_bar(scene, name, text, y_cam_dist=-1.2, z_pos=-1.28,
                     bar_color=(0.14, 0.16, 0.19), txt_color=(0.97, 0.96, 0.92), txt_size=0.21):
    mesh = make_subdivided_plane(name + "_Bar", 8.2, 0.72)
    bar = bpy.data.objects.new(name + "_Bar", mesh)
    scene.collection.objects.link(bar)
    bar.location = Vector((0, y_cam_dist, z_pos))
    bar.rotation_euler = (math.radians(90), 0, 0)
    bar.data.materials.append(flat_emit_mat(f"Mat_Bar_{name}", bar_color, 1.0, alpha=0.84))

    txt, _ = add_tc_text(scene, name + "_Txt", text, size=txt_size, color=txt_color,
                         loc=(0, y_cam_dist - 0.06, z_pos), align_x='CENTER', align_y='CENTER',
                         line_spacing=1.24, font_style="kai", bold_offset=0.001)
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


def make_radial_shader_plane(scene, name, width, height, loc, color_stops, alpha_stops, strength=1.35):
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
    a_ramp.color_ramp.elements[0].position = max(0.04, alpha_stops[0][0])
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


def add_lightning_bolt(scene, name, start_pt, end_pt, color=(0.94, 0.88, 1.0), thickness=0.020, seed=1):
    """Crackling multi-branch xianxia purple-white heavenly lightning bolt!"""
    rng = random.Random(seed)
    root = bpy.data.objects.new(name + "_Root", None)
    scene.collection.objects.link(root)

    mat_core = flat_emit_mat(f"Mat_{name}_Core", (0.98, 0.95, 1.0), 2.5)
    mat_glow = flat_emit_mat(f"Mat_{name}_Glow", (0.62, 0.28, 0.98), 1.6, alpha=0.42)

    def _build_branch(bname, p0, p1, n_seg, jitter, thk):
        pts = []
        for i in range(n_seg + 1):
            t = i / n_seg
            pt = p0.lerp(p1, t)
            if 0 < i < n_seg:
                pt.x += rng.uniform(-jitter, jitter)
                pt.z += rng.uniform(-jitter * 0.35, jitter * 0.35)
            pts.append(pt)
        for pass_name, mat_b, mult, dy in (("Core", mat_core, 1.0, 0.0), ("Glow", mat_glow, 3.2, 0.03)):
            cd = bpy.data.curves.new(f"{bname}_{pass_name}", type='CURVE')
            cd.dimensions = '3D'
            cd.bevel_depth = thk * mult
            sp = cd.splines.new('POLY')
            sp.points.add(len(pts) - 1)
            for idx_p, pt in enumerate(pts):
                sp.points[idx_p].co = (pt.x, pt.y + dy, pt.z, 1.0)
                sp.points[idx_p].radius = max(0.15, 1.15 - 0.85 * (idx_p / n_seg))
            o = bpy.data.objects.new(f"{bname}_{pass_name}", cd)
            scene.collection.objects.link(o)
            o.data.materials.append(mat_b)
            o.parent = root
        return pts

    main_pts = _build_branch(name + "_Main", Vector(start_pt), Vector(end_pt), 26, 0.26, thickness)
    # Add 3 crackling side forks!
    for fi, idx_fork in enumerate((6, 13, 19)):
        fp0 = main_pts[idx_fork].copy()
        fp1 = fp0 + Vector((rng.choice([-1, 1]) * rng.uniform(0.7, 1.4), 0.0, rng.uniform(-1.3, -0.7)))
        _build_branch(f"{name}_Fork{fi}", fp0, fp1, 10, 0.14, thickness * 0.55)
    return root


def recolor_shiwen_gold(mat):
    nt = mat.node_tree
    for n in nt.nodes:
        if n.type == 'VALTORGB':
            n.color_ramp.elements[0].color = (0.35, 0.20, 0.02, 1.0)
            if len(n.color_ramp.elements) > 2:
                n.color_ramp.elements[1].color = (0.85, 0.58, 0.06, 1.0)
            n.color_ramp.elements[-1].color = (1.0, 0.90, 0.35, 1.0)
        elif n.type == 'BSDF_PRINCIPLED':
            if "Emission Strength" in n.inputs:
                n.inputs["Emission Strength"].default_value = 0.55


def build_stage4():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    polish_luozhan_outer_robe()

    CLOUD_PNG = os.path.join(ASSETS, "vfx", "cloud_wisp_layer.png")
    BAL_PNG = os.path.join(ASSETS, "environments", "white_jade_balustrade.png")
    PEAK_PNG = os.path.join(ASSETS, "environments", "qingyu_peak.png")
    JINGONG_PNG = os.path.join(ASSETS, "environments", "jingong_palace_hd.png")
    ALTAR_PNG = os.path.join(ASSETS, "environments", "mingcang_altar_hd.png")
    SHIWEN_BLEND = os.path.join(ASSETS, "props", "shiwen_array.blend")

    ZY_DIR = os.path.join(ASSETS, "characters", "zhangyan")
    XC_PNG = os.path.join(ASSETS, "characters", "xuanche", "xuanche_bust.png")
    LZ_PNG = os.path.join(ASSETS, "characters", "luozhan", "luozhan_bust.png")
    DW_PNG = os.path.join(ASSETS, "characters", "dawei", "dawei_bust.png")
    CJ_PNG = os.path.join(ASSETS, "characters", "chen_jiliang", "chen_bust.png")

    shot_plan = []  # (scene, start_f, end_f, kf_sample, kf_label)

    # =========================================================================
    # S01: 00:00 - 00:03.5 (1..105) | 清沉金宮 · 雲海破曉
    # =========================================================================
    s01 = new_shot_scene("S01_JinGongDawn", 105, bg_color=(0.06, 0.06, 0.09, 1.0))
    set_active_scene(s01)
    bg01 = s01.world.node_tree.nodes["Background"].inputs[0]
    bg01.default_value = (0.06, 0.06, 0.09, 1.0); bg01.keyframe_insert("default_value", frame=1)
    bg01.default_value = (0.22, 0.24, 0.34, 1.0); bg01.keyframe_insert("default_value", frame=105)

    make_radial_shader_plane(
        s01, "S01_GoldDawnGlow", 16.0, 9.5, (0, 6.0, 0.2),
        color_stops=[(0.0, (0.25, 0.18, 0.05)), (0.5, (0.92, 0.68, 0.12)), (1.0, (1.0, 0.96, 0.65))],
        alpha_stops=[(0.05, 0.0), (0.38, 0.55), (0.85, 0.95), (1.0, 1.0)],
        strength=1.5,
    )
    jg01, _ = make_alpha_card(s01, "JinGong_Palace01", JINGONG_PNG, height=4.8, loc=(0, 2.2, 0.35))
    c01_a, _ = make_alpha_card(s01, "S01_CloudBack", CLOUD_PNG, height=5.8, loc=(0, 3.5, -1.3), opacity=0.75)
    c01_b, _ = make_alpha_card(s01, "S01_CloudFore", CLOUD_PNG, height=5.2, loc=(0, -1.2, -1.55), opacity=0.88)
    c01_b.location.x = -0.8; c01_b.keyframe_insert("location", frame=1)
    c01_b.location.x = 0.8; c01_b.keyframe_insert("location", frame=105)

    add_tc_text(s01, "S01_Credit", "《大道爭鋒》水墨仙俠動畫\n配樂：日出峨眉",
                size=0.18, color=(0.95, 0.90, 0.72), loc=(-3.45, -1.5, -1.65),
                align_x='LEFT', align_y='BOTTOM', font_style="kai", line_spacing=1.25)

    cam01 = add_cam(s01, "Cam_S01", (0, -9.8, 0.15), target=(0, 2.0, 0.25), lens=42)
    cam01.keyframe_insert("location", frame=1)
    cam01.location = (0, -7.8, 0.22); cam01.keyframe_insert("location", frame=105)
    shot_plan.append((s01, 1, 105, 65, "S01_JinGongDawn"))

    # =========================================================================
    # S02: 00:03.5 - 00:07.0 (106..210) | 龍門石碑繁體豎排破題
    # =========================================================================
    s02 = new_shot_scene("S02_TitleTC", 105, bg_color=(0.76, 0.89, 0.97, 1.0))
    set_active_scene(s02)
    _, mp02 = make_sky_backdrop(s02, "S02_Sky", loc=(0, 10, 0), size=32.0,
                                c_sky=(0.58, 0.82, 0.96), c_mid=(0.96, 0.96, 0.92))
    mp02.inputs["Location"].default_value = (0, 0, 0); mp02.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp02.inputs["Location"].default_value = (0.35, 0, 0); mp02.inputs["Location"].keyframe_insert("default_value", frame=105)

    cw02, _ = make_alpha_card(s02, "S02_Clouds", CLOUD_PNG, height=5.8, loc=(0, 1.8, -1.2), opacity=0.82)
    cw02.location.x = -0.6; cw02.keyframe_insert("location", frame=1)
    cw02.location.x = 0.6; cw02.keyframe_insert("location", frame=105)

    add_tc_text(s02, "S02_Main", "《大道爭鋒》", size=0.46, color=(0.02, 0.02, 0.02),
                loc=(0.85, 0, 0.15), vertical=True, font_style="stele", line_spacing=0.92,
                rim_color=(0.92, 0.82, 0.38))
    add_tc_text(s02, "S02_Sub1", "第五章　穹隆天破問道來", size=0.25, color=(0.04, 0.04, 0.04),
                loc=(-0.15, 0, 0.05), vertical=True, font_style="xing", line_spacing=0.90,
                rim_color=(0.95, 0.92, 0.72))
    add_tc_text(s02, "S02_Sub2", "第六章　玄聲一震顯正宗", size=0.25, color=(0.04, 0.04, 0.04),
                loc=(-0.85, 0, 0.05), vertical=True, font_style="xing", line_spacing=0.90,
                rim_color=(0.95, 0.92, 0.72))

    add_cam(s02, "Cam_S02", (0, -9.4, 0), target=(0, 0, 0), lens=42)
    shot_plan.append((s02, 106, 210, 55, "S02_TitleTC"))

    # =========================================================================
    # S03: 00:07.0 - 00:14.0 (211..420) | 羅湛道尊 · 金詔封山
    # =========================================================================
    s03 = new_shot_scene("S03_LuozhanDecree", 210, bg_color=(0.12, 0.11, 0.18, 1.0))
    set_active_scene(s03)
    make_sky_backdrop(s03, "S03_DarkSky", loc=(0, 8, 0), size=28.0,
                      c_sky=(0.14, 0.12, 0.22), c_mid=(0.28, 0.24, 0.34))

    make_radial_shader_plane(
        s03, "S03_GoldDecreeAura", 8.0, 8.0, (0, 1.8, 0.3),
        color_stops=[(0.0, (0.25, 0.15, 0.02)), (0.5, (0.85, 0.62, 0.08)), (1.0, (1.0, 0.92, 0.45))],
        alpha_stops=[(0.05, 0.0), (0.35, 0.45), (0.85, 0.85), (1.0, 0.9)],
        strength=1.25,
    )

    lz03, _ = make_alpha_card(s03, "Luozhan_Bust03", LZ_PNG, height=3.85, loc=(0, 0, -0.15))

    # Golden Law Runes descending like unbreakable mountain-sealing chains!
    c_sw3 = append_collection(SHIWEN_BLEND, "Shiwen_Master", s03)
    sw3 = [o for o in c_sw3.objects if o.type == 'MESH']
    if sw3 and sw3[0].data.materials:
        recolor_shiwen_gold(sw3[0].data.materials[0])
    rng3 = random.Random(13)
    for i in range(18):
        src = sw3[i % len(sw3)]
        dup = src.copy(); dup.data = src.data
        s03.collection.objects.link(dup)
        sx = rng3.uniform(-2.1, -1.25) if i % 2 == 0 else rng3.uniform(1.35, 3.4)
        sz0 = rng3.uniform(0.5, 3.2)
        sy = rng3.uniform(0.2, 1.5)
        dup.location = (sx, sy, sz0); dup.keyframe_insert("location", frame=1)
        dup.location = (sx, sy, sz0 - 2.2); dup.keyframe_insert("location", frame=210)
        sc_v = rng3.uniform(0.48, 0.82)
        dup.scale = (sc_v, sc_v, sc_v)
    for o in sw3:
        o.hide_render = True; o.hide_viewport = True

    add_tc_text(s03, "S03_Name", "清沉渾域　【羅湛道尊】", size=0.25, color=(0.98, 0.92, 0.65),
                loc=(-2.85, -0.5, 0.35), vertical=True, font_style="stele", line_spacing=0.92,
                rim_color=(0.12, 0.08, 0.18))
    add_subtitle_bar(s03, "Sub03", "道尊有諭：太上不日巡訪溟空渾域，\n所有溟滄派弟子各安其位，不可擅離山門半步！",
                     y_cam_dist=-1.2, z_pos=-1.28)

    add_sun(s03, (4, -7, 8), energy=2.5)
    cam03 = add_cam(s03, "Cam_S03", (0, -8.4, 0.0), target=(0, 0, 0.0), lens=42)
    cam03.keyframe_insert("location", frame=1)
    cam03.location = (0, -7.9, 0.0); cam03.keyframe_insert("location", frame=210)
    shot_plan.append((s03, 211, 420, 105, "S03_LuozhanDecree"))

    # =========================================================================
    # S04: 00:14.0 - 00:21.5 (421..645, 225f) | 玄澈索取三脈渾域之印 + 翻湧祥雲轉場
    # =========================================================================
    s04 = new_shot_scene("S04_XuancheSeals", 225, bg_color=(0.08, 0.06, 0.04, 1.0))
    set_active_scene(s04)

    # Golden Palace interior backdrop dimmed behind Xuanche
    jg_bg04, _ = make_alpha_card(s04, "S04_JinGongBG", JINGONG_PNG, height=6.8, loc=(0, 3.2, 0.3), opacity=0.28)
    make_radial_shader_plane(
        s04, "S04_BackGold", 7.5, 7.5, (0, 1.6, 0.2),
        color_stops=[(0.0, (0.15, 0.10, 0.02)), (0.6, (0.75, 0.54, 0.10)), (1.0, (1.0, 0.90, 0.45))],
        alpha_stops=[(0.05, 0.0), (0.35, 0.45), (0.85, 0.85), (1.0, 0.92)],
        strength=1.2,
    )

    xc04, _ = make_alpha_card(s04, "Xuanche_Bust04", XC_PNG, height=3.85, loc=(0, 0, -0.15))

    # Three glowing Golden-Jade Domain Seals (三枚渾域之印) floating & converging before Xuanche!
    c_sw4 = append_collection(SHIWEN_BLEND, "Shiwen_Master", s04)
    sw4 = [o for o in c_sw4.objects if o.type == 'MESH']
    if sw4 and sw4[0].data.materials:
        recolor_shiwen_gold(sw4[0].data.materials[0])
    seal_positions = [(-1.85, -0.7, 0.35), (1.85, -0.7, 0.55), (1.65, -0.7, -0.45)]
    for si, (sx, sy, sz) in enumerate(seal_positions):
        halo_s, _ = make_radial_shader_plane(
            s04, f"SealGlow_{si}", 1.25, 1.25, (sx, sy + 0.05, sz),
            color_stops=[(0.0, (0.85, 0.55, 0.05)), (0.6, (1.0, 0.86, 0.25)), (1.0, (1.0, 0.98, 0.75))],
            alpha_stops=[(0.05, 0.0), (0.35, 0.45), (0.85, 0.95), (1.0, 1.0)],
            strength=1.5,
        )
        src = sw4[si % len(sw4)]
        dup = src.copy(); dup.data = src.data
        s04.collection.objects.link(dup)
        dup.scale = (0.55, 0.55, 0.90)
        dup.location = (sx, sy, sz); dup.keyframe_insert("location", frame=1)
        dup.location = (sx * 0.45, sy, -0.85); dup.keyframe_insert("location", frame=165)
        halo_s.location = (sx, sy + 0.05, sz); halo_s.keyframe_insert("location", frame=1)
        halo_s.location = (sx * 0.45, sy + 0.05, -0.85); halo_s.keyframe_insert("location", frame=165)
        dup.rotation_euler = (0, 0, 0); dup.keyframe_insert("rotation_euler", frame=1)
        dup.rotation_euler = (0, math.radians(180), 0); dup.keyframe_insert("rotation_euler", frame=165)
        key_visible(dup, 1, 175); key_visible(halo_s, 1, 175)
    for o in sw4:
        o.hide_render = True; o.hide_viewport = True

    t_xc04, _ = add_tc_text(s04, "S04_Name", "煉神太上　【玄澈道人】", size=0.25, color=(1.0, 0.92, 0.62),
                            loc=(-2.55, -0.4, 0.35), vertical=True, font_style="stele", line_spacing=0.92)
    b04, sub04 = add_subtitle_bar(s04, "Sub04", "為應離空之劫，三脈渾域之印皆交予我，\n明日便去接掌溟滄背後那方造化之地！",
                                  y_cam_dist=-1.2, z_pos=-1.28)
    for o in (t_xc04, b04, sub04): key_visible(o, 1, 172)

    # SEAMLESS BILLOWING CLOUD WIPE TRANSITION (frames 155..225 -> white mist!)
    for ci in range(4):
        cw, _ = make_alpha_card(s04, f"S04_WipeCloud_{ci}", CLOUD_PNG, height=8.5,
                                loc=((ci - 1.5) * 0.8, -2.0 - ci * 0.25, -5.5), opacity=0.96)
        key_visible(cw, 152, None)
        cw.location.z = -5.5; cw.keyframe_insert("location", frame=152)
        cw.location.z = -0.2 + ci * 0.55; cw.keyframe_insert("location", frame=208)

    veil04, _ = make_radial_shader_plane(
        s04, "S04_WhiteVeil", 22.0, 14.0, (0, -3.5, 0),
        color_stops=[(0.0, (1.0, 1.0, 1.0)), (1.0, (1.0, 1.0, 1.0))],
        alpha_stops=[(0.05, 0.95), (1.0, 1.0)],
        strength=1.05,
    )
    key_visible(veil04, 210, None)

    add_sun(s04, (4, -6, 8), energy=2.5)
    add_cam(s04, "Cam_S04", (0, -8.3, 0.0), target=(0, 0, 0.0), lens=42)
    shot_plan.append((s04, 421, 645, 90, "S04_XuancheSeals"))

    # =========================================================================
    # S05: 00:21.5 - 00:32.0 (646..960, 315f) | 嗩吶炸響：撥雲見溟滄兩界法壇 + 陳稷梁悲嘆
    # =========================================================================
    s05 = new_shot_scene("S05_MingcangAltar", 315, bg_color=(0.70, 0.84, 0.92, 1.0))
    set_active_scene(s05)
    make_sky_backdrop(s05, "S05_Sky", loc=(0, 18, 0.5), size=52.0,
                      c_sky=(0.48, 0.72, 0.86), c_mid=(0.90, 0.94, 0.96))

    # Distant Mingcang peaks + cloud sea + monumental 3-tier Bluestone Altar!
    make_alpha_card(s05, "S05_FarPeakL", PEAK_PNG, height=4.2, loc=(-4.5, 8.0, -0.6), opacity=0.45)
    make_alpha_card(s05, "S05_FarPeakR", PEAK_PNG, height=3.6, loc=(4.8, 9.0, -0.8), opacity=0.38, flip_x=True)
    alt05, _ = make_alpha_card(s05, "Mingcang_Altar05", ALTAR_PNG, height=5.2, loc=(0, 1.5, -0.45))
    make_alpha_card(s05, "S05_AltarMist", CLOUD_PNG, height=6.0, loc=(0, 0.2, -2.0), opacity=0.85)

    t_loc05, r_loc05 = add_tc_text(s05, "S05_Loc", "溟空渾域　溟滄駐地法壇", size=0.25, color=(0.04, 0.06, 0.08),
                                   loc=(-3.1, -1.0, 0.3), vertical=True, font_style="stele",
                                   rim_color=(0.94, 0.96, 0.98))
    for o in (t_loc05, r_loc05): key_visible(o, 24, 175)

    # Parting clouds at start of S05 (frames 1..38)
    for side in (-1, 1):
        pc, _ = make_alpha_card(s05, f"S05_PartCloud_{side}", CLOUD_PNG, height=9.5,
                                loc=(side * 0.3, -8.5, 0.0), opacity=0.96)
        pc.location.x = side * 0.3; pc.keyframe_insert("location", frame=1)
        pc.location.x = side * 11.5; pc.keyframe_insert("location", frame=40)
        key_visible(pc, 1, 42)

    # Second half of S05 (frames 175..315): Weathered Mingcang Elder Chen Jiliang closes eyes in heavy sorrow
    cj05, _ = make_alpha_card(s05, "ChenJiliang_05", CJ_PNG, height=3.8, loc=(1.15, -3.2, -0.25))
    t_cj05, _ = add_tc_text(s05, "S05_CJName", "溟滄派　【陳稷梁】", size=0.25, color=(0.04, 0.05, 0.06),
                            loc=(-2.65, -3.2, 0.35), vertical=True, font_style="stele",
                            rim_color=(0.95, 0.96, 0.98))
    b05, sub05 = add_subtitle_bar(s05, "Sub05", "在煉神偉力之前，委實想不出還有何法挽回……\n看來我溟滄一脈被搶奪根基，已成定局。",
                                  y_cam_dist=-4.2, z_pos=-1.32)
    for o in (cj05, t_cj05, b05, sub05): key_visible(o, 175, None)

    cam05 = add_cam(s05, "Cam_S05", (0, -13.5, 0.1), target=(0, 1.5, 0.0), lens=42)
    cam05.location = (0, -13.5, 0.15); cam05.keyframe_insert("location", frame=1)
    cam05.location = (0, -9.2, 0.05); cam05.keyframe_insert("location", frame=174)
    cam05.location = (0, -11.4, -0.05); cam05.keyframe_insert("location", frame=175)
    shot_plan.append((s05, 646, 960, 110, "S05a_MingcangAltar"))
    shot_plan.append((s05, 646, 960, 240, "S05b_ChenJiliang"))

    # =========================================================================
    # S06 & S07 & S08: 00:32.0 - 00:49.5 (961..1485, 525f) | 兩界門開 -> 五色神光 -> 轟退玄澈！
    # =========================================================================
    s06 = new_shot_scene("S06_08_PortalFiveColor", 525, bg_color=(0.05, 0.08, 0.12, 1.0))
    set_active_scene(s06)
    make_sky_backdrop(s06, "S06_DarkHeaven", loc=(0, 16, 0.5), size=48.0,
                      c_sky=(0.08, 0.13, 0.20), c_mid=(0.20, 0.28, 0.36))

    alt06, _ = make_alpha_card(s06, "Altar06", ALTAR_PNG, height=4.6, loc=(0, 1.2, -1.15))

    # Stage 1 (frames 1..195): Pale silver-cyan Portal Light Curtain rising above altar!
    portal_curtain, _ = make_radial_shader_plane(
        s06, "S06_PortalCurtain", 7.2, 8.8, (0, 1.0, 0.75),
        color_stops=[(0.0, (0.10, 0.45, 0.58)), (0.5, (0.55, 0.90, 0.98)), (1.0, (1.0, 1.0, 1.0))],
        alpha_stops=[(0.05, 0.0), (0.28, 0.48), (0.72, 0.92), (1.0, 0.98)],
        strength=1.35,
    )
    portal_curtain.scale = (0.08, 0.08, 1.0); portal_curtain.keyframe_insert("scale", frame=18)
    portal_curtain.scale = (1.15, 1.15, 1.0); portal_curtain.keyframe_insert("scale", frame=130)

    # Stage 2 (frames 195..525): FIVE-COLORED DIVINE RADIANCE (五色光華: 青/赤/黃/白/玄紫) erupting from portal!
    five_color, _ = make_radial_shader_plane(
        s06, "S07_FiveColorRadiance", 11.5, 11.5, (0, 0.85, 0.75),
        color_stops=[
            (0.0, (0.18, 0.08, 0.36)),   # 玄紫 Deep Mystic Violet-Black
            (0.22, (0.06, 0.72, 0.62)),  # 青色 Azure-Emerald
            (0.42, (0.92, 0.22, 0.14)),  # 赤色 Vermilion Flame
            (0.64, (1.0, 0.82, 0.12)),   # 黃色 Imperial Gold
            (0.84, (1.0, 1.0, 1.0)),     # 白色 Blinding Sacred White Core
            (1.0, (1.0, 1.0, 1.0)),
        ],
        alpha_stops=[(0.05, 0.0), (0.20, 0.78), (0.65, 0.98), (1.0, 1.0)],
        strength=1.45,
    )
    key_visible(five_color, 195, None)
    five_color.scale = (0.15, 0.15, 1.0); five_color.keyframe_insert("scale", frame=195)
    five_color.scale = (1.15, 1.15, 1.0); five_color.keyframe_insert("scale", frame=290)
    # At frame 375 ("轟!"), Xuanche tries to compress it (0.85) -> it VIOLENTLY EXPLODES to 2.2x!
    five_color.scale = (0.82, 0.82, 1.0); five_color.keyframe_insert("scale", frame=380)
    five_color.scale = (2.35, 2.35, 1.0); five_color.keyframe_insert("scale", frame=420)

    # Xuanche standing before portal -> hurled back at frame 390!
    xc06, _ = make_alpha_card(s06, "Xuanche_Portal06", XC_PNG, height=2.55, loc=(1.75, -1.2, -0.55))
    xc06.location = (0.0, -0.8, -0.35); xc06.keyframe_insert("location", frame=1)
    xc06.location = (1.65, -1.2, -0.55); xc06.keyframe_insert("location", frame=205)
    xc06.location = (1.45, -1.2, -0.55); xc06.keyframe_insert("location", frame=380)
    xc06.location = (2.85, -1.6, -0.85); xc06.keyframe_insert("location", frame=435)

    b07, sub07 = add_subtitle_bar(s06, "Sub07", "門戶並非太上打開，忽有五色光華透顯而出——\n僅看一眼，便覺心神氣機盡數凝固！",
                                  y_cam_dist=-2.5, z_pos=-1.30)
    key_visible(b07, 205, 360); key_visible(sub07, 205, 360)

    # Giant Stele impact character 「轟！」 when boundless power shatters Xuanche's grasp (frames 392..465)!
    t_boom08, r_boom08 = add_tc_text(s06, "S08_BoomTxt", "轟！", size=1.35, color=(0.05, 0.02, 0.01),
                                     loc=(-1.95, -2.2, 0.55), font_style="stele", rim_color=(1.0, 0.84, 0.18))
    for o in (t_boom08, r_boom08): key_visible(o, 390, 475)

    cam06 = add_cam(s06, "Cam_S06", (0, -9.8, 0.0), target=(0, 0, 0.1), lens=42)
    add_cam_shake(cam06, 390, 485, amp=0.28, seed=88)
    shot_plan.append((s06, 961, 1485, 285, "S07_FiveColorPortal"))
    shot_plan.append((s06, 961, 1485, 415, "S08_PortalBlast"))

    # =========================================================================
    # S09: 00:49.5 - 00:57.5 (1486..1725, 240f) | 電吉他炸響：玄袍張衍自靈光大幕踏出！
    # =========================================================================
    s09 = new_shot_scene("S09_ZhangYanEntrance", 240, bg_color=(1.0, 1.0, 1.0, 1.0))
    set_active_scene(s09)

    # Blazing Five-Color & Deep-Emerald Xuanqi Curtain BEHIND Zhang Yan!
    make_radial_shader_plane(
        s09, "S09_GrandXuanqiHalo", 13.5, 11.0, (0, 1.8, 0.25),
        color_stops=[
            (0.0, (0.85, 0.96, 0.90)),
            (0.22, (0.04, 0.42, 0.26)),
            (0.46, (0.08, 0.58, 0.38)),
            (0.72, (1.0, 0.98, 0.88)),
            (1.0, (1.0, 1.0, 1.0)),
        ],
        alpha_stops=[(0.05, 0.0), (0.18, 0.85), (0.75, 1.0), (1.0, 1.0)],
        strength=1.25,
    )
    make_alpha_card(s09, "S09_AltarTop", ALTAR_PNG, height=4.4, loc=(0, 0.6, -1.65))

    # Zhang Yan stepping forward out of the light curtain (silhouette -> full standing reveal!)
    zy_sil09, _ = make_alpha_card(s09, "ZY_Sil09", os.path.join(ZY_DIR, "zy_back_silhouette.png"),
                                  height=3.9, loc=(0, 0.0, 0.10), nx=20, ny=32)
    add_cloth_wave(zy_sil09, height=0.07, width=1.1, speed=0.11, pin_top=True)
    key_visible(zy_sil09, 1, 78)

    zy_st09, _ = make_alpha_card(s09, "ZY_Stand09", os.path.join(ZY_DIR, "zy_standing.png"),
                                 height=4.05, loc=(0, -0.05, 0.12), nx=20, ny=32)
    add_cloth_wave(zy_st09, height=0.05, width=1.15, speed=0.10, pin_top=True)
    key_visible(zy_st09, 78, None)
    zy_st09.scale = (0.88, 0.88, 1.0); zy_st09.keyframe_insert("scale", frame=78)
    zy_st09.scale = (1.04, 1.04, 1.0); zy_st09.keyframe_insert("scale", frame=240)

    b09, sub09 = add_subtitle_bar(s09, "Sub09", "玄澈道人驚懼退避，凝重言道：\n「自身法力竟如入無底深淵……尊駕何人？！」",
                                  y_cam_dist=-1.2, z_pos=-1.32)
    key_visible(b09, 110, 235); key_visible(sub09, 110, 235)

    add_cam(s09, "Cam_S09", (0, -8.8, 0.0), target=(0, 0, 0.05), lens=42)
    shot_plan.append((s09, 1486, 1725, 150, "S09_ZhangYanEntrance"))

    # =========================================================================
    # S10: 00:57.5 - 01:08.5 (1726..2055, 330f) | 雷霆報號：「溟滄派 · 渡真殿主 · 張衍！」
    # =========================================================================
    s10 = new_shot_scene("S10_ThunderNameReveal", 330, bg_color=(0.04, 0.06, 0.08, 1.0))
    set_active_scene(s10)
    make_sky_backdrop(s10, "S10_StormSky", loc=(0, 10, 0), size=32.0,
                      c_sky=(0.05, 0.09, 0.12), c_mid=(0.14, 0.24, 0.24))

    make_radial_shader_plane(
        s10, "S10_EmeraldBackglow", 7.8, 7.8, (0, 1.6, 0.1),
        color_stops=[(0.0, (0.02, 0.16, 0.14)), (0.55, (0.08, 0.52, 0.36)), (1.0, (0.82, 1.0, 0.92))],
        alpha_stops=[(0.05, 0.0), (0.35, 0.55), (0.85, 0.92), (1.0, 0.98)],
        strength=1.25,
    )

    zy_cl10, _ = make_alpha_card(s10, "ZY_Cl10", os.path.join(ZY_DIR, "zy_bust_closed.png"), height=3.85, loc=(0.35, 0, -0.15))
    zy_op10, _ = make_alpha_card(s10, "ZY_Op10", os.path.join(ZY_DIR, "zy_bust_open.png"), height=3.85, loc=(0.35, 0, -0.15))
    key_visible(zy_cl10, 1, 36)
    key_visible(zy_op10, 36, None)

    # Jagged Heavenly Lightning Bolts flashing at the 3 thunderous name beats (frames 55, 155, 245)!
    bolt1 = add_lightning_bolt(s10, "Bolt_1", (-2.6, 0.8, 3.2), (-1.6, 0.8, -2.4), seed=101)
    bolt2 = add_lightning_bolt(s10, "Bolt_2", (2.7, 0.8, 3.2), (1.8, 0.8, -2.4), seed=202)
    bolt3 = add_lightning_bolt(s10, "Bolt_3", (-0.9, 0.9, 3.4), (1.7, 0.9, -2.5), thickness=0.026, seed=303)
    for ch in bolt1.children: key_visible(ch, 52, 85)
    for ch in bolt2.children: key_visible(ch, 152, 188)
    for ch in bolt3.children: key_visible(ch, 242, 295)

    # Monumental Dragon-Gate Stele Traditional Chinese Columns slamming in 1 -> 2 -> 3!
    n1, r1 = add_tc_text(s10, "Rev_1", "溟滄派", size=0.46, color=(0.98, 0.98, 0.96),
                         loc=(-1.75, -0.5, 0.45), vertical=True, font_style="stele", rim_color=(0.12, 0.75, 0.52))
    n2, r2 = add_tc_text(s10, "Rev_2", "渡真殿主", size=0.46, color=(0.98, 0.98, 0.96),
                         loc=(-2.55, -0.5, 0.35), vertical=True, font_style="stele", rim_color=(0.12, 0.75, 0.52))
    n3, r3 = add_tc_text(s10, "Rev_3", "張衍", size=0.68, color=(1.0, 0.95, 0.72),
                         loc=(2.45, -0.5, 0.25), vertical=True, font_style="stele", rim_color=(0.85, 0.52, 0.08))
    for o in (n1, r1): key_visible(o, 52, None)
    for o in (n2, r2): key_visible(o, 152, None)
    for o in (n3, r3): key_visible(o, 242, None)

    cam10 = add_cam(s10, "Cam_S10", (0, -8.3, 0.0), target=(0, 0, 0.0), lens=42)
    add_cam_shake(cam10, 52, 74, amp=0.14, seed=11)
    add_cam_shake(cam10, 152, 176, amp=0.16, seed=22)
    add_cam_shake(cam10, 242, 278, amp=0.24, seed=33)
    shot_plan.append((s10, 1726, 2055, 265, "S10_ThunderNameReveal"))

    # =========================================================================
    # S11: 01:08.5 - 01:18.8 (2056..2364, 309f) | 玄澈擺譜 · 張衍淡漠一拂袖！
    # =========================================================================
    s11 = new_shot_scene("S11_XuancheRankSleeve", 309, bg_color=(1.0, 1.0, 1.0, 1.0))
    set_active_scene(s11)

    # Part A (frames 1..215): Xuanche straightens up trying to pull seniority rank
    xc11, _ = make_alpha_card(s11, "Xuanche_11", XC_PNG, height=3.85, loc=(0, 0, -0.15))
    b11, sub11 = add_subtitle_bar(s11, "Sub11", "玄澈挺身提聲道：「你既是溟滄派之人，輩位必居我下，\n想必與下界那方造化之地有所牽連，我乃——」",
                                  y_cam_dist=-1.2, z_pos=-1.28)
    for o in (xc11, b11, sub11): key_visible(o, 1, 215)

    # Part B (frames 215..309): Zhang Yan indifferent gaze -> sweeping sleeve strike across frame!
    zy_sf11, _ = make_alpha_card(s11, "ZY_Gaze11", os.path.join(ZY_DIR, "zy_bust_sword_finger.png"),
                                 height=3.85, loc=(0, 0, -0.15))
    key_visible(zy_sf11, 215, 272)

    pov_sweep11, _ = make_alpha_card(s11, "ZY_SleeveSweep11", os.path.join(ZY_DIR, "zy_pov_hand.png"),
                                     height=3.9, loc=(2.5, -0.9, -0.2))
    key_visible(pov_sweep11, 270, None)
    pov_sweep11.location = (2.8, -0.9, -0.3); pov_sweep11.keyframe_insert("location", frame=270)
    pov_sweep11.location = (-1.6, -1.5, 0.1); pov_sweep11.keyframe_insert("location", frame=309)
    pov_sweep11.scale = (0.9, 0.9, 1.0); pov_sweep11.keyframe_insert("scale", frame=270)
    pov_sweep11.scale = (1.75, 1.75, 1.0); pov_sweep11.keyframe_insert("scale", frame=309)

    add_cam(s11, "Cam_S11", (0, -8.2, 0.0), target=(0, 0, 0.0), lens=42)
    shot_plan.append((s11, 2056, 2364, 120, "S11a_XuancheBoast"))
    shot_plan.append((s11, 2056, 2364, 250, "S11b_ZhangYanSleeve"))

    # =========================================================================
    # S12: 01:18.8 - 01:26.5 (2365..2595, 231f) | 01:19 嗩吶最高潮！一袖蕩滅玄澈意識化身！
    # =========================================================================
    s12 = new_shot_scene("S12_SleeveAnnihilation", 231, bg_color=(1.0, 1.0, 1.0, 1.0))
    set_active_scene(s12)

    # Massive Concentric Emerald-Ink Xuanqi Tsunami sweeping across the screen!
    tsunami12, _ = make_radial_shader_plane(
        s12, "S12_XuanqiTsunami", 13.0, 10.0, (-1.2, 0.8, 0.0),
        color_stops=[
            (0.0, (1.0, 1.0, 1.0)),
            (0.20, (0.04, 0.44, 0.26)),
            (0.42, (0.85, 0.98, 0.90)),
            (0.64, (0.03, 0.36, 0.20)),
            (0.86, (0.95, 1.0, 0.96)),
            (1.0, (1.0, 1.0, 1.0)),
        ],
        alpha_stops=[(0.05, 0.0), (0.18, 0.85), (0.75, 0.98), (1.0, 1.0)],
        strength=1.25,
    )
    tsunami12.location = (-3.5, 0.8, 0.0); tsunami12.keyframe_insert("location", frame=1)
    tsunami12.location = (2.8, 0.8, 0.0); tsunami12.keyframe_insert("location", frame=125)
    tsunami12.scale = (0.7, 0.7, 1.0); tsunami12.keyframe_insert("scale", frame=1)
    tsunami12.scale = (2.2, 2.2, 1.0); tsunami12.keyframe_insert("scale", frame=135)
    key_visible(tsunami12, 1, 142)

    # Xuanche shattering & dissolving in the Xuanqi wave (frames 1..135)!
    xc12, xc12_mat = make_alpha_card(s12, "Xuanche_Shatter12", XC_PNG, height=3.85, loc=(0.4, 0.0, -0.15), nx=32, ny=40)
    w_shatter = xc12.modifiers.new("ShatterWave", type='WAVE')
    w_shatter.use_x = True; w_shatter.use_y = True; w_shatter.width = 0.38; w_shatter.narrowness = 2.8; w_shatter.speed = 0.35
    w_shatter.height = 0.0; w_shatter.keyframe_insert("height", frame=1)
    w_shatter.height = 0.65; w_shatter.keyframe_insert("height", frame=125)
    xc12.location = (0.2, 0, -0.15); xc12.keyframe_insert("location", frame=1)
    xc12.location = (2.2, 0, 0.15); xc12.keyframe_insert("location", frame=128)
    op_node = xc12_mat.node_tree.nodes.get("OpacityMul")
    op_node.inputs[1].default_value = 1.0; op_node.inputs[1].keyframe_insert("default_value", frame=24)
    op_node.inputs[1].default_value = 0.0; op_node.inputs[1].keyframe_insert("default_value", frame=128)
    key_visible(xc12, 1, 132)

    t_you12, r_you12 = add_tc_text(s12, "S12_YouTxt", "「你……！」", size=0.58, color=(0.05, 0.02, 0.02),
                                   loc=(-2.1, -0.5, 0.45), font_style="stele", rim_color=(1.0, 0.85, 0.25))
    for o in (t_you12, r_you12): key_visible(o, 6, 115)

    # Frame 138..231: Pure serene negative space — Zhang Yan standing completely calm as if nothing happened!
    zy_calm12, _ = make_alpha_card(s12, "ZY_CalmStand12", os.path.join(ZY_DIR, "zy_standing.png"),
                                   height=3.95, loc=(0, 0, -0.05), nx=18, ny=28)
    add_cloth_wave(zy_calm12, height=0.035, width=1.2, speed=0.08, pin_top=True)
    b12, sub12 = add_subtitle_bar(s12, "Sub12", "僅僅拂袖之間，玄澈道人意識化身便轟然破碎，\n徹底淹沒於無邊玄氣之中！",
                                  y_cam_dist=-1.2, z_pos=-1.28)
    for o in (zy_calm12, b12, sub12): key_visible(o, 138, None)

    cam12 = add_cam(s12, "Cam_S12", (0, -8.5, 0.0), target=(0, 0, 0.0), lens=42)
    add_cam_shake(cam12, 4, 65, amp=0.25, seed=55)
    shot_plan.append((s12, 2365, 2595, 58, "S12a_XuancheShatter"))
    shot_plan.append((s12, 2365, 2595, 185, "S12b_ZhangYanCalm"))

    # =========================================================================
    # S13: 01:26.5 - 01:34.5 (2596..2835, 240f) | 步下法壇 · 「那又如何？」
    # =========================================================================
    s13 = new_shot_scene("S13_SoWhat", 240, bg_color=(1.0, 1.0, 1.0, 1.0))
    set_active_scene(s13)

    # Part A (frames 1..120): Luozhan trembling & bowing before Zhang Yan's silhouette atop white jade steps!
    sky13, _ = make_sky_backdrop(s13, "S13_Sky", loc=(0, 4.0, 0.5), size=20.0,
                                 c_sky=(0.62, 0.85, 0.96), c_mid=(0.97, 0.99, 1.0))
    bal13, _ = make_alpha_card(s13, "S13_JadeSteps", BAL_PNG, height=2.2, loc=(0, 0.6, -0.75), opacity=0.88)
    zy_bk13, _ = make_alpha_card(s13, "ZY_Back13", os.path.join(ZY_DIR, "zy_back_silhouette.png"),
                                 height=3.8, loc=(-1.15, 0.0, -0.10), nx=20, ny=32)
    add_cloth_wave(zy_bk13, height=0.06, width=1.15, speed=0.10, pin_top=True)
    lz13, _ = make_alpha_card(s13, "Luozhan_Tremble13", LZ_PNG, height=2.9, loc=(1.85, -0.3, -0.55))
    b13a, sub13a = add_subtitle_bar(s13, "Sub13A", "羅湛道尊俯身一禮，勉強顫聲開口：\n「這位太上，那一位玄澈太上乃是祖師弟子……」",
                                    y_cam_dist=-1.2, z_pos=-1.28)
    for o in (sky13, bal13, zy_bk13, lz13, b13a, sub13a): key_visible(o, 1, 122)

    # Part B (frames 122..240): Stark pure-white close-up of Zhang Yan + monumental Stele 「那又如何？」!
    zy_op13, _ = make_alpha_card(s13, "ZY_Close13", os.path.join(ZY_DIR, "zy_bust_open.png"),
                                 height=3.95, loc=(0.45, 0, -0.15))
    t_sw13, r_sw13 = add_tc_text(s13, "S13_SoWhatTxt", "那又如何？", size=0.62, color=(0.02, 0.02, 0.02),
                                 loc=(-1.95, -0.5, 0.25), vertical=True, font_style="stele",
                                 rim_color=(0.88, 0.76, 0.22))
    for o in (zy_op13, t_sw13, r_sw13): key_visible(o, 122, None)

    add_cam(s13, "Cam_S13", (0, -8.4, 0.0), target=(0, 0, 0.0), lens=42)
    shot_plan.append((s13, 2596, 2835, 180, "S13_SoWhat"))

    # =========================================================================
    # S14: 01:34.5 - 01:40.8 (2836..3024, 189f) | 一言定鼎 · 驚雷漩渦遣散諸脈！
    # =========================================================================
    s14 = new_shot_scene("S14_ThunderBanish", 189, bg_color=(0.08, 0.14, 0.14, 1.0))
    set_active_scene(s14)

    # Stage A (frames 1..125): Zhang Yan atop Altar with surging Emerald Xuanqi & Heavenly Thunder!
    aura14, _ = make_radial_shader_plane(
        s14, "S14_XuanqiStorm", 11.0, 9.0, (0, 1.5, 0.15),
        color_stops=[(0.0, (0.04, 0.22, 0.18)), (0.45, (0.08, 0.56, 0.36)), (1.0, (0.85, 1.0, 0.92))],
        alpha_stops=[(0.05, 0.0), (0.25, 0.75), (0.75, 0.98), (1.0, 1.0)],
        strength=1.2,
    )
    alt14, _ = make_alpha_card(s14, "S14_Altar", ALTAR_PNG, height=4.4, loc=(0, 0.4, -1.55))
    zy14, _ = make_alpha_card(s14, "S14_ZY", os.path.join(ZY_DIR, "zy_standing.png"), height=3.85, loc=(0, 0.0, 0.05))
    b14, sub14 = add_subtitle_bar(s14, "Sub14", "我溟滄派之事，還輪不到爾等前來言說！\n現下可以回去，但此事終需給我溟滄一個交代！",
                                  y_cam_dist=-1.2, z_pos=-1.28)
    bolt14_l = add_lightning_bolt(s14, "S14_BoltL", (-3.1, 1.2, 3.2), (-1.4, 1.2, -1.8), thickness=0.026, seed=404)
    bolt14_r = add_lightning_bolt(s14, "S14_BoltR", (3.0, 1.2, 3.2), (1.5, 1.2, -1.8), thickness=0.026, seed=505)
    for o in (aura14, alt14, zy14, b14, sub14): key_visible(o, 1, 128)
    for ch in list(bolt14_l.children) + list(bolt14_r.children): key_visible(ch, 92, 128)

    # Stage B (frames 128..189): Top-Down Gangyun Thunder Vortex wiping all outer-sect masters from the sky!
    gy14, _ = make_sky_backdrop(s14, "S14_Gangyun", loc=(0, 1.5, 0.0), size=16.0,
                                c_sky=(0.82, 0.85, 0.86), c_mid=(0.95, 0.97, 0.97), noise_scale=6.2)
    vh14, _ = make_radial_shader_plane(
        s14, "S14_Vortex", 6.4, 6.4, (0, 0.5, 0.0),
        color_stops=[(0.0, (0.90, 0.93, 0.92)), (0.35, (0.14, 0.50, 0.38)), (0.78, (0.05, 0.28, 0.20)), (1.0, (0.02, 0.18, 0.14))],
        alpha_stops=[(0.05, 0.0), (0.22, 0.78), (0.55, 0.98), (1.0, 1.0)],
        strength=1.05,
    )
    vh14.scale = (0.65, 0.65, 1.0); vh14.keyframe_insert("scale", frame=128)
    vh14.scale = (1.75, 1.75, 1.0); vh14.keyframe_insert("scale", frame=189)
    for o in (gy14, vh14): key_visible(o, 128, None)

    cam14 = add_cam(s14, "Cam_S14", (0, -8.6, 0.0), target=(0, 0, 0.0), lens=42)
    add_cam_shake(cam14, 98, 138, amp=0.22, seed=77)
    shot_plan.append((s14, 2836, 3024, 106, "S14_ThunderBanish"))

    # =========================================================================
    # S15 & S16: 01:40.8 - 01:49.67 (3025..3290, 266f) | 洋洪派大濰真人洞府驚魂 · 留白收尾
    # =========================================================================
    s15 = new_shot_scene("S15_16_DaweiEpilogue", 266, bg_color=(0.72, 0.86, 0.94, 1.0))
    set_active_scene(s15)
    _, mp15 = make_sky_backdrop(s15, "S15_Sky", loc=(0, 8, 0.4), size=26.0,
                                c_sky=(0.46, 0.74, 0.90), c_mid=(0.92, 0.96, 0.98))
    mp15.inputs["Location"].default_value = (0, 0, 0); mp15.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp15.inputs["Location"].default_value = (0.4, 0, 0); mp15.inputs["Location"].keyframe_insert("default_value", frame=266)

    # Part A (frames 1..92): Misty Immortal Cave Peak (reusing qingyu_peak + cloud_wisp_layer!)
    pk15, _ = make_alpha_card(s15, "S15_CavePeak", PEAK_PNG, height=3.8, loc=(0, 1.2, -0.2), flip_x=True)
    ms15, _ = make_alpha_card(s15, "S15_Mist", CLOUD_PNG, height=5.5, loc=(0, 0.2, -1.15), opacity=0.90)
    t_loc15, _ = add_tc_text(s15, "S15_Loc", "洋洪派　洞府駐地", size=0.28, color=(0.03, 0.04, 0.05),
                             loc=(-2.75, -0.4, 0.2), vertical=True, font_style="stele")
    for o in (pk15, ms15, t_loc15): key_visible(o, 1, 92)

    # Part B (frames 92..240): Dawei Zhenren jolting awake pale with shock!
    dw15, _ = make_alpha_card(s15, "Dawei_15", DW_PNG, height=3.95, loc=(0, 0, -0.12))
    dw15.location = (0, 0, -1.8); dw15.keyframe_insert("location", frame=92)
    dw15.location = (0, 0, -0.12); dw15.keyframe_insert("location", frame=116)
    t_dw15, _ = add_tc_text(s15, "S15_DWName", "【大濰真人】", size=0.29, color=(0.03, 0.04, 0.05),
                            loc=(-2.35, -0.4, 0.35), vertical=True, font_style="stele")
    b15, sub15 = add_subtitle_bar(s15, "Sub15", "居然是太上道祖？！溟滄派為何會有這等人物？\n既有這等人物，那你為何不早些說出來？！",
                                  y_cam_dist=-1.2, z_pos=-1.28)
    for o in (dw15, t_dw15, b15, sub15): key_visible(o, 92, 240)

    # Crisp pure-white final drum hit ending (frames 240..266)
    end_w = bpy.data.objects.new("S16_WhiteEnd", make_subdivided_plane("S16_W", 14.0, 10.0))
    s15.collection.objects.link(end_w)
    end_w.location = (0, -3.5, 0); end_w.rotation_euler = (math.radians(90), 0, 0)
    end_w.data.materials.append(flat_emit_mat("Mat_S16_White", (1.0, 1.0, 1.0), 1.0))
    key_visible(end_w, 240, None)

    add_cam(s15, "Cam_S15", (0, -8.3, 0.0), target=(0, 0, 0.0), lens=42)
    shot_plan.append((s15, 3025, 3290, 165, "S15_DaweiShock"))

    # =========================================================================
    # Build EDIT_MASTER Timeline (1920x1080, 30fps, 3290 frames + BGM)
    # =========================================================================
    master = bpy.data.scenes.new("EDIT_MASTER")
    configure_scene(master, 1, TOTAL_FRAMES, bg_color=(0, 0, 0, 1), res=(RES_X, RES_Y))
    master.render.image_settings.media_type = 'VIDEO'
    master.render.ffmpeg.format = 'MPEG4'
    master.render.ffmpeg.codec = 'H264'
    master.render.ffmpeg.constant_rate_factor = 'HIGH'
    master.render.ffmpeg.audio_codec = 'AAC'
    master.render.ffmpeg.audio_bitrate = 192
    master.render.filepath = os.path.join(RENDERS_DIR, "ep01_qiong_long_tian_po_1080p.mp4")

    se = master.sequence_editor_create()
    se.strips.new_sound(name="BGM_Emei_30fps", filepath=REF_MP4, channel=1, frame_start=1)

    added = set()
    for sc, f_start, f_end, _, _ in shot_plan:
        if sc.name in added:
            continue
        added.add(sc.name)
        strip = se.strips.new_scene(name=sc.name, scene=sc, channel=2, frame_start=f_start)
        strip.frame_final_end = f_end + 1

    for sc in list(bpy.data.scenes):
        if sc.name == "Scene":
            bpy.data.scenes.remove(sc)

    set_active_scene(master)
    master_blend = os.path.join(os.path.dirname(os.path.abspath(__file__)), "master.blend")
    bpy.ops.wm.save_as_mainfile(filepath=master_blend)
    print(f"Saved Stage 4 master blend: {master_blend}")

    # Render 16 keyframe previews (960x540) across all acts for visual QA before full 1080p render!
    for sc, _, _, kf_f, kf_label in shot_plan:
        set_active_scene(sc)
        sc.render.resolution_x = 960
        sc.render.resolution_y = 540
        sc.frame_set(kf_f)
        sc.render.filepath = os.path.join(KF4_DIR, f"{kf_label}.png")
        bpy.ops.render.render(write_still=True)
        sc.render.resolution_x = RES_X
        sc.render.resolution_y = RES_Y

    set_active_scene(master)
    bpy.ops.wm.save_as_mainfile(filepath=master_blend)
    print("Rendered all Stage 4 QA keyframes successfully!")


if __name__ == "__main__":
    build_stage4()

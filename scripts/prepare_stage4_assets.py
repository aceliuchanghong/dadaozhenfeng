"""
Prepare Stage 4 High-Detail 2D Ink-Line Derived Assets (Zero low-poly 3D blocks!):
1. assets/environments/jingong_palace_derived.png  (Imperial Gold & Obsidian Palace from jiaoche_pavilion_hd)
2. assets/environments/mingcang_altar_derived.png  (3-Tier Carved Bluestone Ritual Altar from jade balustrade + cliff rock grain)
3. assets/characters/luozhan/luozhan_bust.png      (Royal-Purple & Gold Backlit Ink Daozun)
4. assets/characters/dawei/dawei_bust.png          (Deep Indigo-Slate Daozun)
5. assets/characters/chen_jiliang/chen_bust.png    (Silver-Haired Weathered Charcoal-Ink Mingcang Elder)
All stored in clean canonical paths so future custom portraits can hot-swap 1:1.
"""
import os
import numpy as np
import bpy

ROOT = r"c:\Users\Administrator\project\dadaozhenfeng"
ASSETS = os.path.join(ROOT, "assets")


def load_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4)).copy()
    bpy.data.images.remove(img)
    return px  # row 0 is bottom in Blender images!


def save_rgba(px, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    h, w, _ = px.shape
    img = bpy.data.images.new(os.path.basename(path), width=w, height=h, alpha=True)
    img.pixels[:] = np.clip(px, 0.0, 1.0).ravel()
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)
    print(f"Saved derived asset: {path} ({w}x{h})")


def build_jingong_palace():
    """Crop side canopies/wheels off jiaoche_pavilion_hd and grade into majestic Imperial Gold & Obsidian Jin Gong!"""
    px = load_rgba(os.path.join(ASSETS, "environments", "jiaoche_pavilion_hd.png"))
    h, w, _ = px.shape
    out = np.zeros_like(px)
    # Keep central palace (x: 23%..77%, y: 15%..96% where y=0 is bottom)
    x0, x1 = int(w * 0.235), int(w * 0.765)
    y0 = int(h * 0.145)
    sub = px[y0:, x0:x1, :].copy()

    # Re-grade colors: turn crimson/cyan accents into rich imperial gold & deep obsidian bronze!
    r, g, b, a = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2], sub[:, :, 3]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    # Detect dark ink lines / dark hall interior (keep jet black!)
    dark_mask = lum < 0.16
    # Detect white jade railings (warm ivory-gold!)
    white_mask = (r > 0.72) & (g > 0.72) & (b > 0.70)
    # Everything else -> gleaming imperial gold / bronze-amber gradient
    nr = np.where(dark_mask, r * 0.7, np.where(white_mask, lum * 1.02, np.clip(lum * 1.45 + 0.12, 0, 1)))
    ng = np.where(dark_mask, g * 0.7, np.where(white_mask, lum * 0.96, np.clip(lum * 1.08 + 0.04, 0, 1)))
    nb = np.where(dark_mask, b * 0.75, np.where(white_mask, lum * 0.82, np.clip(lum * 0.35, 0, 1)))

    sub[:, :, 0], sub[:, :, 1], sub[:, :, 2] = nr, ng, nb
    sh, sw, _ = sub.shape
    ox = (w - sw) // 2
    oy = (h - sh) // 2
    out[oy:oy + sh, ox:ox + sw, :] = sub

    # Add a wide monumental white-jade & gold ceremonial base plinth under Jin Gong
    bal = load_rgba(os.path.join(ASSETS, "environments", "white_jade_balustrade.png"))
    bh, bw, _ = bal.shape
    # Extract non-empty rows of balustrade
    ys = np.where(bal[:, :, 3].max(axis=1) > 0.1)[0]
    if len(ys) > 0:
        b_strip = bal[ys[0]:ys[-1] + 1, :, :]
        # Subsample 2x vertically to fit as wide grand terrace at bottom of Jin Gong
        b_small = b_strip[::2, :, :].copy()
        bsh = b_small.shape[0]
        by0 = max(10, oy - bsh // 2)
        alpha_b = b_small[:, :, 3:4]
        out[by0:by0 + bsh, :, :3] = b_small[:, :, :3] * alpha_b + out[by0:by0 + bsh, :, :3] * (1.0 - alpha_b)
        out[by0:by0 + bsh, :, 3:4] = np.maximum(out[by0:by0 + bsh, :, 3:4], alpha_b)

    save_rgba(out, os.path.join(ASSETS, "environments", "jingong_palace_hd.png"))


def build_mingcang_altar():
    """Composite a 3-tier monumental carved bluestone-jade ritual altar from white_jade_balustrade + rock ink texture!"""
    bal = load_rgba(os.path.join(ASSETS, "environments", "white_jade_balustrade.png"))
    peak = load_rgba(os.path.join(ASSETS, "environments", "qingyu_peak.png"))
    h, w, _ = bal.shape
    out = np.zeros((h, w, 4), dtype=np.float32)

    ys = np.where(bal[:, :, 3].max(axis=1) > 0.12)[0]
    strip = bal[ys[0]:ys[-1] + 1, :, :].copy()
    # Tint balustrade slightly cool celadon-bluestone
    strip[:, :, 0] *= 0.84
    strip[:, :, 1] *= 0.91
    strip[:, :, 2] *= 0.93
    sh = strip.shape[0]

    # Sample rock grain from central region of qingyu_peak
    ph, pw, _ = peak.shape
    rock_tex = peak[int(ph * 0.35):int(ph * 0.65), int(pw * 0.35):int(pw * 0.65), :3]

    # Build 3 stepped stone tiers (bottom widest -> top platform)
    tiers = [
        (0.92, int(h * 0.10), int(h * 0.13)),
        (0.72, int(h * 0.25), int(h * 0.11)),
        (0.54, int(h * 0.38), int(h * 0.09)),
    ]
    for width_ratio, y_base, slab_h in tiers:
        tw = int(w * width_ratio)
        tx0 = (w - tw) // 2
        # Stone slab body with crisp dark ink outline & rock-ink grain
        slab = np.zeros((slab_h, tw, 4), dtype=np.float32)
        # Tile rock_tex across slab
        ry = np.arange(slab_h) % rock_tex.shape[0]
        rx = np.arange(tw) % rock_tex.shape[1]
        grain = rock_tex[np.ix_(ry, rx)]
        slab[:, :, 0] = grain[:, :, 0] * 0.52 + 0.08
        slab[:, :, 1] = grain[:, :, 1] * 0.58 + 0.11
        slab[:, :, 2] = grain[:, :, 2] * 0.60 + 0.13
        slab[:, :, 3] = 1.0
        # Crisp 4px dark ink border + cyan-jade engraved horizontal rune line
        slab[:4, :, :3] = 0.03; slab[-4:, :, :3] = 0.03
        slab[:, :5, :3] = 0.03; slab[:, -5:, :3] = 0.03
        mid_y = slab_h // 2
        slab[mid_y - 2:mid_y + 2, 24:-24, 0] = 0.12
        slab[mid_y - 2:mid_y + 2, 24:-24, 1] = 0.68
        slab[mid_y - 2:mid_y + 2, 24:-24, 2] = 0.66

        out[y_base:y_base + slab_h, tx0:tx0 + tw, :] = slab

        # Place carved balustrade atop this tier!
        idx_x = np.linspace(0, w - 1, tw).astype(np.int32)
        idx_y = np.linspace(0, sh - 1, int(sh * 0.55)).astype(np.int32)
        b_scaled = strip[np.ix_(idx_y, idx_x)]
        bh_s = b_scaled.shape[0]
        by0 = y_base + slab_h - 3
        if by0 + bh_s < h:
            ab = b_scaled[:, :, 3:4]
            out[by0:by0 + bh_s, tx0:tx0 + tw, :3] = b_scaled[:, :, :3] * ab + out[by0:by0 + bh_s, tx0:tx0 + tw, :3] * (1 - ab)
            out[by0:by0 + bh_s, tx0:tx0 + tw, 3:4] = np.maximum(out[by0:by0 + bh_s, tx0:tx0 + tw, 3:4], ab)

    save_rgba(out, os.path.join(ASSETS, "environments", "mingcang_altar_hd.png"))


def build_supporting_daozuns():
    """
    Create distinct, high-craft Chinese donghua portraits for Luozhan, Dawei/Miaoyu, and Elder Chen
    by re-styling/backlighting our crisp ink-line portraits so every character is visually unmistakable!
    """
    # 1. Luozhan Daozun (羅湛道尊): Austere backlit royal-purple & dark-gold Daozun (derived from mirrored xuanche_bust)
    xc = load_rgba(os.path.join(ASSETS, "characters", "xuanche", "xuanche_bust.png"))
    lz = xc[:, ::-1, :].copy()  # mirror slightly for distinct silhouette
    r, g, b, a = lz[:, :, 0], lz[:, :, 1], lz[:, :, 2], lz[:, :, 3]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    is_gold = (r - b) > 0.14  # crown & brocade collar trim!
    is_skin = (r > 0.88) & (g > 0.80) & (b > 0.76) & ((r - b) > 0.03) & (~is_gold)
    is_hair = (lum > 0.65) & (lum < 0.93) & ((r - b) <= 0.04)
    is_robe_white = (lum >= 0.91) & (~is_skin) & (~is_gold)
    is_ink = lum < 0.22

    # Turn white robe into deep regal obsidian-purple (#261338), hair into jet-black, keep gold trim & pale austere face!
    nr = np.where(is_ink, r, np.where(is_gold, r * 0.95, np.where(is_robe_white, 0.17, np.where(is_hair, 0.06, r * 0.96))))
    ng = np.where(is_ink, g, np.where(is_gold, g * 0.78, np.where(is_robe_white, 0.08, np.where(is_hair, 0.06, g * 0.94))))
    nb = np.where(is_ink, b, np.where(is_gold, b * 0.25, np.where(is_robe_white, 0.26, np.where(is_hair, 0.08, b * 0.94))))
    lz[:, :, 0], lz[:, :, 1], lz[:, :, 2] = nr, ng, nb
    save_rgba(lz, os.path.join(ASSETS, "characters", "luozhan", "luozhan_bust.png"))

    # 2. Dawei / Miaoyu Daoist (大濰真人 / 渺玉道尊): Deep Indigo-Slate robe & jade-silver hairpin (derived from lingya_bust)
    ly = load_rgba(os.path.join(ASSETS, "characters", "lingya", "lingya_bust.png"))
    dw = ly.copy()
    r, g, b, a = dw[:, :, 0], dw[:, :, 1], dw[:, :, 2], dw[:, :, 3]
    is_cyan_robe = (b > 0.55) & (g > 0.55) & (r < 0.25)
    # Shift bright cyan robe to deep solemn slate-indigo (#1E2F4D)
    dw[:, :, 0] = np.where(is_cyan_robe, 0.14, r)
    dw[:, :, 1] = np.where(is_cyan_robe, 0.21, g)
    dw[:, :, 2] = np.where(is_cyan_robe, 0.36, b)
    save_rgba(dw, os.path.join(ASSETS, "characters", "dawei", "dawei_bust.png"))

    # 3. Chen Jiliang (溟滄派陳稷梁): Closed-eyes heavy sighing Mingcang elder in weathered ash-grey robe & silver-grey hair!
    zy_cl = load_rgba(os.path.join(ASSETS, "characters", "zhangyan", "zy_bust_closed.png"))
    cj = zy_cl[:, ::-1, :].copy()
    r, g, b, a = cj[:, :, 0], cj[:, :, 1], cj[:, :, 2], cj[:, :, 3]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    h_c = cj.shape[0]
    y_grid = np.linspace(0.0, 1.0, h_c)[:, None]  # 0=bottom(robe), 1=top(crown/hair)
    is_green = (g - r) > 0.15
    is_black_hair = (lum < 0.14) & (y_grid > 0.44) & (y_grid < 0.80)
    is_black_crown = (lum < 0.14) & (y_grid >= 0.80)
    is_black_robe = (lum < 0.14) & (y_grid <= 0.44)

    # Elder silver-grey hair, humble dark-wood crown (remove Zhang Yan's green crown rune & forehead dot!), charcoal-grey robe!
    nr = np.where(is_green & (y_grid > 0.5), np.where(y_grid >= 0.8, 0.24, 0.96),
         np.where(is_black_hair, 0.52, np.where(is_black_crown, 0.22, np.where(is_black_robe, 0.24, r))))
    ng = np.where(is_green & (y_grid > 0.5), np.where(y_grid >= 0.8, 0.20, 0.95),
         np.where(is_black_hair, 0.53, np.where(is_black_crown, 0.19, np.where(is_black_robe, 0.25, g))))
    nb = np.where(is_green & (y_grid > 0.5), np.where(y_grid >= 0.8, 0.16, 0.94),
         np.where(is_black_hair, 0.55, np.where(is_black_crown, 0.16, np.where(is_black_robe, 0.27, b))))
    cj[:, :, 0], cj[:, :, 1], cj[:, :, 2] = nr, ng, nb
    save_rgba(cj, os.path.join(ASSETS, "characters", "chen_jiliang", "chen_bust.png"))


if __name__ == "__main__":
    build_jingong_palace()
    build_mingcang_altar()
    build_supporting_daozuns()

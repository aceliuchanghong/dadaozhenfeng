"""
Reusable 2.5D Ink-Wash Asset Cutout Tool (Blender Python)
Usage:
  blender --background --python scripts/cutout_utils.py -- <mode: white|black|cloud> <input_path> <output_png>
"""
import os
import sys
from collections import deque
import numpy as np
import bpy


def load_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4)).copy()
    bpy.data.images.remove(img)
    return px


def save_rgba(px, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    h, w, _ = px.shape
    out = bpy.data.images.new(os.path.basename(path), width=w, height=h, alpha=True)
    out.pixels[:] = np.clip(px, 0.0, 1.0).ravel()
    out.filepath_raw = path
    out.file_format = 'PNG'
    out.save()
    bpy.data.images.remove(out)


def cutout_white_floodfill(in_path, out_path, thresh=0.91):
    """Border flood-fill white background removal (preserves white skin/robes inside black ink outlines)."""
    px = load_rgba(in_path)
    h, w, _ = px.shape
    rgb = px[:, :, :3]
    is_white = (rgb[:, :, 0] > thresh) & (rgb[:, :, 1] > thresh) & (rgb[:, :, 2] > thresh)
    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_white[0, x]: visited[0, x] = True; q.append((0, x))
        if is_white[h - 1, x]: visited[h - 1, x] = True; q.append((h - 1, x))
    for y in range(h):
        if is_white[y, 0] and not visited[y, 0]: visited[y, 0] = True; q.append((y, 0))
        if is_white[y, w - 1] and not visited[y, w - 1]: visited[y, w - 1] = True; q.append((y, w - 1))
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_white[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    alpha = np.where(visited, 0.0, 1.0).astype(np.float32)
    dilated = visited.copy()
    dilated[1:, :] |= visited[:-1, :]
    dilated[:-1, :] |= visited[1:, :]
    dilated[:, 1:] |= visited[:, :-1]
    dilated[:, :-1] |= visited[:, 1:]
    edge = dilated & (~visited)
    lum = (rgb[:, :, 0] + rgb[:, :, 1] + rgb[:, :, 2]) / 3.0
    alpha = np.where(edge & (lum > 0.76), np.clip((1.0 - lum) / 0.24, 0.0, 1.0), alpha)
    px[:, :, 3] = alpha
    save_rgba(px, out_path)
    print(f"[white] Saved {out_path} ({w}x{h}), transparent={visited.mean():.2%}")


def cutout_black_key(in_path, out_path, mode="black"):
    """Extract pure white architecture/jade (mode='black') or soft mist/clouds (mode='cloud') from #000000 background."""
    px = load_rgba(in_path)
    rgb = px[:, :, :3]
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    if mode == "cloud":
        alpha = np.clip((lum - 0.04) / 0.82, 0.0, 1.0).astype(np.float32)
        px[:, :, 0] = np.clip(rgb[:, :, 0] * 0.35 + 0.65, 0.0, 1.0)
        px[:, :, 1] = np.clip(rgb[:, :, 1] * 0.35 + 0.65, 0.0, 1.0)
        px[:, :, 2] = np.clip(rgb[:, :, 2] * 0.35 + 0.65, 0.0, 1.0)
        px[:, :, 3] = alpha
    else:
        is_black = (rgb[:, :, 0] < 0.09) & (rgb[:, :, 1] < 0.09) & (rgb[:, :, 2] < 0.09)
        px[:, :, 3] = np.where(is_black, 0.0, np.clip((lum - 0.05) / 0.12, 0.0, 1.0)).astype(np.float32)
    save_rgba(px, out_path)
    print(f"[{mode}] Saved {out_path}, mean_alpha={px[:,:,3].mean():.2%}")


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(argv) != 3:
        print("Usage: blender --background --python scripts/cutout_utils.py -- <white|black|cloud> <in_path> <out_png>")
        sys.exit(1)
    mode, inp, outp = argv
    if mode == "white":
        cutout_white_floodfill(inp, outp)
    else:
        cutout_black_key(inp, outp, mode=mode)

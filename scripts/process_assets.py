"""
Master Asset Processing Pipeline for Doodieman 4399 Remake.
Exports scaled transparent RGBA PNGs + exact doll_anchors.json into assets/sprites/:
- 13 Doodieman poses (9 original + 4 newly added signature poses)
- 9 Hanging Voodoo Doll states (scaled to h=285 with exact top-rope pivot JSON)
- 6 Authentic 4399 Flash props (normal poop, giant mega-poop, dung-bomb,
  splat decal, DIY plunger poop-blaster gun, explosion_boom)
- 1 Nostalgic dim rustic wooden room stage background (960x640)
"""
import json
import os
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_DIR = os.path.join(PROJECT_DIR, "raw_assets")
SPRITES_DIR = os.path.join(PROJECT_DIR, "assets", "sprites")
QA_PREVIEW = os.path.join(PROJECT_DIR, "build", "final_assets_qa.png")

SRC_HERO_9 = os.path.join(UPLOAD_DIR, "media_1797949230710_2bc52c57.png")
SRC_HERO_4 = os.path.join(UPLOAD_DIR, "media_1797950094318_bbae3314.jpg")
SRC_DOLL_9 = os.path.join(UPLOAD_DIR, "media_1797949316287_4df25635.jpg")
SRC_PROPS_6 = os.path.join(UPLOAD_DIR, "media_1797950128848_2398b5dd.jpg")
SRC_BG_WOOD = os.path.join(UPLOAD_DIR, "media_1797950113876_92d45169.jpg")


def remove_white_bg(img_rgb: Image.Image, thresh: int = 230, sat_tol: int = 26) -> Image.Image:
    rgba = img_rgb.convert("RGBA")
    arr = np.array(rgba, dtype=np.uint8)
    h, w, _ = arr.shape
    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)

    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    is_white = (min_c >= thresh) & ((max_c - min_c) <= sat_tol)

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_white[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if is_white[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if is_white[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if is_white[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_white[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    alpha = arr[:, :, 3].copy()
    alpha[visited] = 0

    cur_bg = visited.copy()
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    neutral = (max_c - min_c) <= 34

    for _ in range(2):
        dil = np.zeros((h, w), dtype=bool)
        dil[1:, :] |= cur_bg[:-1, :]
        dil[:-1, :] |= cur_bg[1:, :]
        dil[:, 1:] |= cur_bg[:, :-1]
        dil[:, :-1] |= cur_bg[:, 1:]
        fringe = dil & (~cur_bg) & (alpha > 0)

        nf = fringe & neutral & (lum > 78)
        new_a = np.clip((244.0 - lum) / 166.0 * 255.0, 0, 255).astype(np.uint8)
        alpha[nf] = np.minimum(alpha[nf], new_a[nf])
        arr[nf, 0] = np.minimum(arr[nf, 0], 42)
        arr[nf, 1] = np.minimum(arr[nf, 1], 36)
        arr[nf, 2] = np.minimum(arr[nf, 2], 34)
        cur_bg |= (alpha < 40)

    arr[:, :, 3] = alpha
    return Image.fromarray(arr, mode="RGBA")


def flood_clear_seed(img_rgba: Image.Image, fx: float, fy: float, thresh: int = 215) -> Image.Image:
    arr = np.array(img_rgba, dtype=np.uint8)
    h, w, _ = arr.shape
    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)
    a = arr[:, :, 3]
    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    is_w = (a > 80) & (min_c >= thresh) & ((max_c - min_c) <= 28)

    sy = max(0, min(h - 1, int(round(fy * h))))
    sx = max(0, min(w - 1, int(round(fx * w))))
    found = None
    for dy in range(-7, 8):
        for dx in range(-7, 8):
            ny, nx = sy + dy, sx + dx
            if 0 <= ny < h and 0 <= nx < w and is_w[ny, nx]:
                found = (ny, nx)
                break
        if found:
            break
    if not found:
        return img_rgba

    vis = np.zeros((h, w), dtype=bool)
    q = deque([found])
    vis[found] = True
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not vis[ny, nx] and is_w[ny, nx]:
                vis[ny, nx] = True
                q.append((ny, nx))

    arr[vis, 3] = 0
    dil = np.zeros((h, w), dtype=bool)
    dil[1:, :] |= vis[:-1, :]
    dil[:-1, :] |= vis[1:, :]
    dil[:, 1:] |= vis[:, :-1]
    dil[:, :-1] |= vis[:, 1:]
    fr = dil & (~vis) & (arr[:, :, 3] > 0)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    nf = fr & ((max_c - min_c) <= 34) & (lum > 78)
    arr[nf, 3] = np.minimum(arr[nf, 3], np.clip((244.0 - lum) / 166.0 * 255.0, 0, 255).astype(np.uint8)[nf])
    arr[nf, 0] = np.minimum(arr[nf, 0], 42)
    arr[nf, 1] = np.minimum(arr[nf, 1], 36)
    arr[nf, 2] = np.minimum(arr[nf, 2], 34)
    return Image.fromarray(arr, mode="RGBA")


def tight_crop(img_rgba: Image.Image, pad: int = 4, alpha_min: int = 20) -> Image.Image:
    arr = np.array(img_rgba)
    mask = arr[:, :, 3] > alpha_min
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return img_rgba
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    out = Image.new("RGBA", (x1 - x0 + pad * 2, y1 - y0 + pad * 2), (0, 0, 0, 0))
    out.paste(img_rgba.crop((x0, y0, x1, y1)), (pad, pad))
    return out


def scale_by_height(img: Image.Image, target_h: int) -> Image.Image:
    w, h = img.size
    nw = max(1, int(round(w * (target_h / float(h)))))
    return img.resize((nw, target_h), Image.LANCZOS)


def scale_by_width(img: Image.Image, target_w: int) -> Image.Image:
    w, h = img.size
    nh = max(1, int(round(h * (target_w / float(w)))))
    return img.resize((target_w, nh), Image.LANCZOS)


def scale_max_dim(img: Image.Image, max_dim: int) -> Image.Image:
    w, h = img.size
    sc = max_dim / float(max(w, h))
    return img.resize((max(1, int(round(w * sc))), max(1, int(round(h * sc)))), Image.LANCZOS)


def find_bands(has_arr):
    bands = []
    in_b = False
    start = 0
    for i, v in enumerate(has_arr):
        if v and not in_b:
            start = i
            in_b = True
        elif not v and in_b:
            bands.append((start, i))
            in_b = False
    if in_b:
        bands.append((start, len(has_arr)))
    return bands


def process_hero_9():
    sheet = Image.open(SRC_HERO_9).convert("RGBA")
    arr = np.array(sheet)
    alpha_mask = arr[:, :, 3] > 10
    row_bands = find_bands(alpha_mask.any(axis=1))
    col_bands = find_bands(alpha_mask.any(axis=0))
    W, H = sheet.size
    if len(row_bands) != 3:
        row_bands = [(0, H // 3), (H // 3, 2 * H // 3), (2 * H // 3, H)]
    if len(col_bands) != 3:
        col_bands = [(0, W // 3), (W // 3, 2 * W // 3), (2 * W // 3, W)]

    specs = [
        ("hero_thumbsup", 232),
        ("hero_idle", 230),
        ("hero_run", 224),
        ("hero_moon", 224),
        ("hero_aim", 222),
        ("hero_jump", 228),
        ("hero_cheer", 234),
        ("hero_squat", 205),
        ("hero_sneak", 228),
    ]
    out = {}
    for idx, (name, target_h) in enumerate(specs):
        r, c = divmod(idx, 3)
        cell = sheet.crop((col_bands[c][0], row_bands[r][0], col_bands[c][1], row_bands[r][1]))
        spr = scale_by_height(tight_crop(cell, pad=4, alpha_min=10), target_h)
        spr.save(os.path.join(SPRITES_DIR, f"{name}.png"))
        out[name] = spr
    return out


def process_hero_4():
    sheet = Image.open(SRC_HERO_4).convert("RGB")
    W, H = sheet.size
    cw, ch = W // 2, H // 2
    names = ["hero_lying", "hero_rocket", "hero_flip", "hero_strain"]
    out = {}
    for idx, name in enumerate(names):
        r, c = divmod(idx, 2)
        cell = sheet.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch))
        padded = Image.new("RGB", (cell.width + 8, cell.height + 8), (255, 255, 255))
        padded.paste(cell, (4, 4))
        cleaned = remove_white_bg(padded, thresh=230)
        cleaned = cleaned.crop((4, 4, cleaned.width - 4, cleaned.height - 4))
        spr = tight_crop(cleaned, pad=4)

        if name == "hero_lying":
            # Clear enclosed arm-loop triangle behind head
            spr = flood_clear_seed(spr, 0.13, 0.72, thresh=215)
            spr = flood_clear_seed(spr, 0.16, 0.78, thresh=215)
            spr = scale_by_width(spr, 232)
        elif name == "hero_rocket":
            spr = scale_by_width(spr, 252)
        elif name == "hero_flip":
            # Clear enclosed white loop inside tucked knees/arms if present
            spr = flood_clear_seed(spr, 0.45, 0.44, thresh=215)
            spr = scale_by_height(spr, 212)
        elif name == "hero_strain":
            spr = scale_by_height(spr, 230)

        spr.save(os.path.join(SPRITES_DIR, f"{name}.png"))
        out[name] = spr
    return out


def process_doll_9():
    sheet = Image.open(SRC_DOLL_9).convert("RGB")
    W, H = sheet.size
    cw, ch = W / 3.0, H / 3.0
    names = [
        "doll_idle", "doll_scared", "doll_hit_right",
        "doll_dizzy", "doll_hit_hard", "doll_messy",
        "doll_angry", "doll_ko", "doll_upside_down",
    ]
    out = {}
    anchors = {}

    for idx, name in enumerate(names):
        r, c = divmod(idx, 3)
        x0, y0 = int(round(c * cw)), int(round(r * ch))
        x1, y1 = int(round((c + 1) * cw)), int(round((r + 1) * ch))
        cell = sheet.crop((x0, y0, x1, y1))
        padded = Image.new("RGB", (cell.width + 8, cell.height + 8), (255, 255, 255))
        padded.paste(cell, (4, 4))
        cleaned = remove_white_bg(padded, thresh=230)
        cleaned = cleaned.crop((4, 4, cleaned.width - 4, cleaned.height - 4))
        spr = tight_crop(cleaned, pad=4)

        if name == "doll_messy":
            spr = flood_clear_seed(spr, 0.50, 0.85, thresh=218)
            arr = np.array(spr, dtype=np.uint8)
            mh, mw, _ = arr.shape
            # Remove floating floor mud puddle cleanly from bottom
            arr[int(mh * 0.94):, :, 3] = 0
            arr[int(mh * 0.90):, :int(mw * 0.22), 3] = 0
            arr[int(mh * 0.90):, int(mw * 0.78):, 3] = 0
            spr = tight_crop(Image.fromarray(arr, mode="RGBA"), pad=4)

        # Standardize all doll states to exact h=285px
        spr = scale_by_height(spr, 285)
        spr.save(os.path.join(SPRITES_DIR, f"{name}.png"))
        out[name] = spr

        # Compute exact top-rope pivot_x from top 10px of non-transparent pixels
        arr_s = np.array(spr)
        top_band = arr_s[3:14, :, 3] > 60
        _, xs = np.where(top_band)
        pivot_x = float(xs.mean()) if len(xs) > 0 else spr.width / 2.0
        anchors[name] = {
            "pivot_x": round(pivot_x, 1),
            "pivot_y": 5.0,
            "w": spr.width,
            "h": spr.height,
        }

    with open(os.path.join(SPRITES_DIR, "doll_anchors.json"), "w", encoding="utf-8") as f:
        json.dump(anchors, f, indent=2)
    return out


def process_props_6():
    sheet = Image.open(SRC_PROPS_6).convert("RGB")
    W, H = sheet.size
    cw, ch = W / 3.0, H / 2.0
    specs = [
        ("poop_normal", 64),
        ("poop_giant", 168),
        ("poop_bomb", 84),
        ("splat_decal", 94),
        ("poop_gun", 158),
        ("explosion_boom", 192),
    ]
    out = {}
    for idx, (name, max_dim) in enumerate(specs):
        r, c = divmod(idx, 3)
        x0, y0 = int(round(c * cw)), int(round(r * ch))
        x1, y1 = int(round((c + 1) * cw)), int(round((r + 1) * ch))
        cell = sheet.crop((x0, y0, x1, y1))
        padded = Image.new("RGB", (cell.width + 8, cell.height + 8), (255, 255, 255))
        padded.paste(cell, (4, 4))
        cleaned = remove_white_bg(padded, thresh=232)
        cleaned = cleaned.crop((4, 4, cleaned.width - 4, cleaned.height - 4))
        spr = tight_crop(cleaned, pad=4)

        if name == "poop_gun":
            # Clear enclosed white gap inside the top pipe handle and trigger guard
            spr = flood_clear_seed(spr, 0.36, 0.24, thresh=210)
            spr = flood_clear_seed(spr, 0.44, 0.65, thresh=210)
            spr = scale_by_width(spr, max_dim)
        else:
            spr = scale_max_dim(spr, max_dim)

        spr.save(os.path.join(SPRITES_DIR, f"{name}.png"))
        out[name] = spr
    return out


def process_background():
    bg = Image.open(SRC_BG_WOOD).convert("RGB")
    bg.resize((960, 640), Image.LANCZOS).save(os.path.join(SPRITES_DIR, "bg_stage.png"))
    # Clean up obsolete files if present so sprites dir stays tidy
    for stale in ("explosion.png", "bg_backyard.png"):
        p = os.path.join(SPRITES_DIR, stale)
        if os.path.exists(p):
            os.remove(p)


def make_checkerboard(w, h, cell=12):
    bg = Image.new("RGB", (w, h), (86, 102, 126))
    d = ImageDraw.Draw(bg)
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            if ((x // cell) + (y // cell)) % 2 == 1:
                d.rectangle([x, y, x + cell - 1, y + cell - 1], fill=(108, 124, 148))
    return bg


def build_qa_sheet(hero4, doll9, props6):
    items = [
        ("hero_lying", hero4["hero_lying"]),
        ("hero_rocket", hero4["hero_rocket"]),
        ("hero_flip", hero4["hero_flip"]),
        ("hero_strain", hero4["hero_strain"]),
        ("doll_messy", doll9["doll_messy"]),
        ("poop_normal", props6["poop_normal"]),
        ("poop_giant", props6["poop_giant"]),
        ("poop_bomb", props6["poop_bomb"]),
        ("splat_decal", props6["splat_decal"]),
        ("poop_gun", props6["poop_gun"]),
        ("explosion_boom", props6["explosion_boom"]),
    ]
    cols, rows = 4, 3
    cw, ch, m = 240, 230, 16
    img = Image.new("RGB", (m * (cols + 1) + cw * cols, m * (rows + 1) + ch * rows), (242, 245, 250))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 16)
    except Exception:
        font = ImageFont.load_default()

    for idx, (label, spr) in enumerate(items):
        r, c = divmod(idx, cols)
        px = m + c * (cw + m)
        py = m + r * (ch + m)
        chk = make_checkerboard(cw - 4, ch - 34, cell=12)
        img.paste(chk, (px + 2, py + 2))
        draw.rectangle([px, py, px + cw, py + ch], outline=(140, 155, 175), width=2)
        draw.rectangle([px + 2, py + ch - 32, px + cw - 2, py + ch - 2], fill=(255, 255, 255))
        sw, sh = spr.size
        sc = min((cw - 20) / sw, (ch - 48) / sh, 1.0)
        nw, nh = max(1, int(sw * sc)), max(1, int(sh * sc))
        sr = spr.resize((nw, nh), Image.LANCZOS)
        img.paste(sr, (px + (cw - nw) // 2, py + 8 + (ch - 42 - nh) // 2), sr)
        draw.text((px + 10, py + ch - 26), f"{label} ({sw}x{sh})", fill=(24, 28, 36), font=font)

    img.save(QA_PREVIEW)
    print("Saved QA preview:", QA_PREVIEW)


def main():
    os.makedirs(SPRITES_DIR, exist_ok=True)
    h9 = process_hero_9()
    h4 = process_hero_4()
    d9 = process_doll_9()
    p6 = process_props_6()
    process_background()
    build_qa_sheet(h4, d9, p6)
    png_count = len([f for f in os.listdir(SPRITES_DIR) if f.endswith(".png")])
    print(f"Done! Exported {png_count} PNGs + doll_anchors.json to {SPRITES_DIR}")


if __name__ == "__main__":
    main()

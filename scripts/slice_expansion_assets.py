"""
Slice and matte the 12 new expansion sprites (6 new Doodieman poses + 6 classic props)
into assets/sprites/ with anti-aliased edge cleanup and QA preview.
"""
import os
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(PROJECT_ROOT, "assets", "sprites")
QA_OUT = os.path.join(PROJECT_ROOT, "build", "expansion_12sprites_qa.png")

UPLOAD_DIR = os.path.join(PROJECT_ROOT, "raw_assets")
PROPS2_SRC = os.path.join(UPLOAD_DIR, "media_1797951961915_8c1fc255.jpg")
HERO2_SRC = os.path.join(UPLOAD_DIR, "media_1797951985585_6f85f55c.jpg")

PROPS2_NAMES = [
    ("prop_cannon",     "加农炮",   185),
    ("prop_trampoline", "弹簧蹦床", 185),
    ("prop_fart_cloud", "毒气屁云", 195),
    ("prop_tornado",    "棕色旋风", 220),
    ("prop_toilet",     "卡通马桶", 170),
    ("prop_plunger",    "马桶搋子", 130),
]

HERO2_NAMES = [
    ("hero_handstand",  "倒立旋转", 215),
    ("hero_slide",      "低空滑铲", 175),
    ("hero_helicopter", "直升机转", 195),
    ("hero_sit",        "坏笑骑坐", 205),
    ("hero_cover_ears", "捂耳躲炮", 215),
    ("hero_puffed",     "鼓气憋屁", 215),
]


def remove_white_bg(img_rgb: Image.Image, thresh: int = 232, sat_max: int = 26) -> Image.Image:
    rgba = img_rgb.convert("RGBA")
    arr = np.array(rgba, dtype=np.uint8)
    h, w, _ = arr.shape
    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)

    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    is_white = (min_c >= thresh) & ((max_c - min_c) <= sat_max)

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
    neutral = (max_c - min_c) <= 32
    for _ in range(2):
        dil = np.zeros((h, w), dtype=bool)
        dil[1:, :] |= cur_bg[:-1, :]
        dil[:-1, :] |= cur_bg[1:, :]
        dil[:, 1:] |= cur_bg[:, :-1]
        dil[:, :-1] |= cur_bg[:, 1:]
        fringe = dil & (~cur_bg) & (alpha > 0)
        nf = fringe & neutral & (lum > 78)
        new_a = np.clip((245.0 - lum) / 167.0 * 255.0, 0, 255).astype(np.uint8)
        alpha[nf] = np.minimum(alpha[nf], new_a[nf])
        arr[nf, 0] = np.minimum(arr[nf, 0], 45)
        arr[nf, 1] = np.minimum(arr[nf, 1], 38)
        arr[nf, 2] = np.minimum(arr[nf, 2], 36)
        cur_bg |= (alpha < 40)

    arr[:, :, 3] = alpha
    return Image.fromarray(arr, mode="RGBA")


def flood_clear_seed(img: Image.Image, sx: int, sy: int, thresh: int = 225) -> Image.Image:
    arr = np.array(img, dtype=np.uint8)
    h, w, _ = arr.shape
    if not (0 <= sy < h and 0 <= sx < w):
        return img
    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)
    a = arr[:, :, 3]
    is_w = (a > 100) & (np.minimum(np.minimum(r, g), b) >= thresh) & ((np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)) <= 26)
    if not is_w[sy, sx]:
        return img
    vis = np.zeros((h, w), dtype=bool)
    q = deque([(sy, sx)])
    vis[sy, sx] = True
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
    nf = fr & ((np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)) <= 32) & (lum > 78)
    arr[nf, 3] = np.minimum(arr[nf, 3], np.clip((245.0 - lum) / 167.0 * 255.0, 0, 255).astype(np.uint8)[nf])
    arr[nf, 0] = np.minimum(arr[nf, 0], 45)
    arr[nf, 1] = np.minimum(arr[nf, 1], 38)
    arr[nf, 2] = np.minimum(arr[nf, 2], 36)
    return Image.fromarray(arr, mode="RGBA")


def tight_crop(img: Image.Image, pad: int = 4) -> Image.Image:
    arr = np.array(img)
    ys, xs = np.where(arr[:, :, 3] > 20)
    if len(xs) == 0:
        return img
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    out = Image.new("RGBA", (x1 - x0 + pad * 2, y1 - y0 + pad * 2), (0, 0, 0, 0))
    out.paste(img.crop((x0, y0, x1, y1)), (pad, pad))
    return out


def make_checker(w, h, cell=14):
    bg = Image.new("RGB", (w, h), (86, 106, 132))
    d = ImageDraw.Draw(bg)
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            if ((x // cell) + (y // cell)) % 2 == 1:
                d.rectangle([x, y, x + cell - 1, y + cell - 1], fill=(110, 130, 156))
    return bg


def slice_grid(src_path: str, specs: list, is_hero: bool):
    sheet = Image.open(src_path).convert("RGB")
    W, H = sheet.size
    cw, ch = W / 3.0, H / 2.0
    results = []

    for idx, (name, label, target_dim) in enumerate(specs):
        r_i, c_i = divmod(idx, 3)
        cell = sheet.crop((int(round(c_i * cw)), int(round(r_i * ch)), int(round((c_i + 1) * cw)), int(round((r_i + 1) * ch))))
        padded = Image.new("RGB", (cell.width + 8, cell.height + 8), (255, 255, 255))
        padded.paste(cell, (4, 4))
        cleaned = remove_white_bg(padded, thresh=232, sat_max=28)
        cleaned = cleaned.crop((4, 4, cleaned.width - 4, cleaned.height - 4))
        cleaned = tight_crop(cleaned, pad=4)

        # Clean enclosed armpit/arm-loop holes on specific hero poses (preserving white eyes, teeth, 'D'!)
        w, h = cleaned.size
        if name == "hero_handstand":
            # Left and right enclosed spaces between straight arms and upside-down head
            for rx, ry in [(0.30, 0.86), (0.70, 0.86)]:
                cleaned = flood_clear_seed(cleaned, int(w * rx), int(h * ry), thresh=225)
        elif name == "hero_cover_ears":
            # Left and right elbow loops when hands cover ears
            for rx, ry in [(0.22, 0.34), (0.80, 0.34)]:
                cleaned = flood_clear_seed(cleaned, int(w * rx), int(h * ry), thresh=225)
        elif name == "hero_slide":
            # Enclosed gap between the two outstretched sliding legs
            for rx, ry in [(0.74, 0.78), (0.70, 0.76)]:
                cleaned = flood_clear_seed(cleaned, int(w * rx), int(h * ry), thresh=220)
        elif name == "hero_sit":
            # Tiny enclosed triangle inside right arm/chest fold
            for rx, ry in [(0.59, 0.56), (0.56, 0.56)]:
                cleaned = flood_clear_seed(cleaned, int(w * rx), int(h * ry), thresh=220)

        if is_hero:
            scale = target_dim / cleaned.height
        else:
            scale = target_dim / max(cleaned.width, cleaned.height)
        nw, nh = max(8, int(round(cleaned.width * scale))), max(8, int(round(cleaned.height * scale)))
        resized = cleaned.resize((nw, nh), Image.LANCZOS)
        resized.save(os.path.join(OUT_DIR, f"{name}.png"))
        results.append((name, label, resized))
        print(f"Saved {name}.png: {resized.size}")
    return results


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    res_hero = slice_grid(HERO2_SRC, HERO2_NAMES, is_hero=True)
    res_props = slice_grid(PROPS2_SRC, PROPS2_NAMES, is_hero=False)
    all_res = res_hero + res_props

    # Build 4x3 QA preview on slate checkerboard
    cols, rows = 4, 3
    cw, ch, pad = 250, 240, 16
    pw = pad * (cols + 1) + cw * cols
    ph = pad * (rows + 1) + ch * rows
    preview = Image.new("RGB", (pw, ph), (242, 245, 250))
    draw = ImageDraw.Draw(preview)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 18)
    except Exception:
        font = ImageFont.load_default()

    for idx, (name, label, spr) in enumerate(all_res):
        r_i, c_i = divmod(idx, cols)
        px = pad + c_i * (cw + pad)
        py = pad + r_i * (ch + pad)
        preview.paste(make_checker(cw - 4, ch - 36), (px + 2, py + 2))
        draw.rectangle([px, py, px + cw, py + ch], outline=(145, 160, 180), width=2)
        draw.rectangle([px + 2, py + ch - 34, px + cw - 2, py + ch - 2], fill=(255, 255, 255))

        sw, sh = spr.size
        sc = min((cw - 20) / sw, (ch - 50) / sh, 1.0)
        nw, nh = int(sw * sc), int(sh * sc)
        spr_r = spr.resize((nw, nh), Image.LANCZOS)
        preview.paste(spr_r, (px + (cw - nw) // 2, py + 6 + (ch - 44 - nh) // 2), spr_r)
        draw.text((px + 12, py + ch - 29), f"{label} ({name})", fill=(24, 28, 36), font=font)

    preview.save(QA_OUT)
    print("Saved QA preview:", QA_OUT)


if __name__ == "__main__":
    main()

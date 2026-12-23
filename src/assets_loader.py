"""
Sprite loader with automatic size normalization and dynamic top-rope anchor detection.
Guarantees crisp sizing and pixel-exact rope attachment regardless of source PNG resolution.
"""
import os
import pygame
from src.config import SCREEN_H, SCREEN_W, SPRITES_DIR

# Target normalized pixel sizes for consistent 960x640 classic Flash stage proportions
TARGET_HEIGHTS = {
    "hero_squat": 198,
    "hero_lying": 152,
    "hero_slide": 168,
    "hero_rocket": 175,
    "hero_flip": 185,
    "hero_helicopter": 188,
    "hero_sit": 205,
    "hero_handstand": 212,
}
DEFAULT_HERO_H = 220
DEFAULT_DOLL_H = 285

PROP_MAX_DIM = {
    "poop_normal": 58,
    "poop_giant": 188,
    "poop_bomb": 72,
    "splat_decal": 78,
    "poop_gun": 156,
    "explosion_boom": 205,
    "explosion": 205,
    "prop_cannon": 185,
    "prop_trampoline": 188,
    "prop_fart_cloud": 210,
    "prop_tornado": 240,
    "prop_toilet": 172,
    "prop_plunger": 124,
}


class AssetManager:
    def __init__(self):
        self.sprites: dict[str, pygame.Surface] = {}
        self.doll_anchors: dict[str, tuple[float, float]] = {}
        self._load_all()

    def _normalize(self, key: str, surf: pygame.Surface) -> pygame.Surface:
        w, h = surf.get_size()
        if w <= 0 or h <= 0:
            return surf
        if key.startswith("bg_"):
            if (w, h) != (SCREEN_W, SCREEN_H):
                return pygame.transform.smoothscale(surf, (SCREEN_W, SCREEN_H))
            return surf
        if key.startswith("hero_"):
            th = TARGET_HEIGHTS.get(key, DEFAULT_HERO_H)
            if h != th:
                tw = max(8, int(round(w * (th / h))))
                return pygame.transform.smoothscale(surf, (tw, th))
            return surf
        if key.startswith("doll_"):
            th = DEFAULT_DOLL_H
            if h != th:
                tw = max(8, int(round(w * (th / h))))
                return pygame.transform.smoothscale(surf, (tw, th))
            return surf
        if key in PROP_MAX_DIM:
            max_d = PROP_MAX_DIM[key]
            if max(w, h) != max_d:
                sc = max_d / max(w, h)
                return pygame.transform.smoothscale(surf, (max(8, int(round(w * sc))), max(8, int(round(h * sc)))))
        return surf

    def _detect_top_rope_pivot(self, surf: pygame.Surface) -> tuple[float, float]:
        """Scan top rows of a normalized doll sprite to locate the exact rope centerline."""
        w, h = surf.get_size()
        xs = []
        top_y = None
        for y in range(min(28, h)):
            row_xs = [x for x in range(w) if surf.get_at((x, y)).a > 80]
            if row_xs:
                if top_y is None:
                    top_y = y
                xs.extend(row_xs)
                if y - top_y >= 8:
                    break
        if xs and top_y is not None:
            return sum(xs) / len(xs), float(top_y + 2)
        return w / 2.0, 4.0

    def _load_all(self):
        has_display = pygame.display.get_surface() is not None
        for fname in sorted(os.listdir(SPRITES_DIR)):
            if not fname.lower().endswith(".png"):
                continue
            key = os.path.splitext(fname)[0]
            full = os.path.join(SPRITES_DIR, fname)
            surf = pygame.image.load(full)
            surf = self._normalize(key, surf)
            if has_display:
                surf = surf.convert() if key.startswith("bg_") else surf.convert_alpha()
            self.sprites[key] = surf
            if key.startswith("doll_"):
                self.doll_anchors[key] = self._detect_top_rope_pivot(surf)

    def has(self, key: str) -> bool:
        return key in self.sprites

    def get(self, key: str) -> pygame.Surface:
        return self.sprites[key]

    def get_doll_anchor(self, state: str) -> tuple[float, float]:
        return self.doll_anchors.get(state, (self.sprites[state].get_width() / 2.0, 4.0))

"""
Dynamic interactive stage props (cannon, trampoline, toxic fart cloud,
brown tornado, cartoon toilet, flying plunger) used by advanced skills 12-18.
"""
import math
import random
import pygame
from src.assets_loader import AssetManager


class StageProp:
    def __init__(
        self,
        sprite_key: str,
        x: float,
        y: float,
        scale_x: float = 1.0,
        scale_y: float = 1.0,
        angle: float = 0.0,
        alpha: int = 255,
        anchor: str = "midbottom",  # "midbottom" | "center"
        layer: str = "front",       # "back" | "front"
        wobble: float = 0.0,
    ):
        self.sprite_key = sprite_key
        self.x = float(x)
        self.y = float(y)
        self.scale_x = float(scale_x)
        self.scale_y = float(scale_y)
        self.angle = float(angle)
        self.alpha = int(alpha)
        self.anchor = anchor
        self.layer = layer
        self.wobble = float(wobble)
        self.alive = True


class StagePropManager:
    def __init__(self, assets: AssetManager):
        self.assets = assets
        self.props: list[StageProp] = []

    def add(self, prop: StageProp) -> StageProp:
        self.props.append(prop)
        return prop

    def remove(self, prop: StageProp):
        prop.alive = False

    def clear(self):
        self.props.clear()

    def update(self, dt: float):
        _ = dt
        self.props = [p for p in self.props if p.alive]

    def draw(self, surface: pygame.Surface, layer: str, ox: int, oy: int):
        for p in self.props:
            if not p.alive or p.layer != layer or not self.assets.has(p.sprite_key):
                continue
            spr = self.assets.get(p.sprite_key)
            w = max(8, int(spr.get_width() * p.scale_x))
            h = max(8, int(spr.get_height() * p.scale_y))
            img = pygame.transform.smoothscale(spr, (w, h))
            if abs(p.angle) > 0.4:
                img = pygame.transform.rotozoom(img, p.angle, 1.0)
            if p.alpha < 255:
                img = img.copy()
                img.set_alpha(max(0, min(255, int(p.alpha))))

            wx = random.uniform(-p.wobble, p.wobble) if p.wobble > 0 else 0.0
            wy = random.uniform(-p.wobble, p.wobble) if p.wobble > 0 else 0.0
            px = int(p.x + wx) + ox
            py = int(p.y + wy) + oy
            rect = img.get_rect(center=(px, py)) if p.anchor == "center" else img.get_rect(midbottom=(px, py))
            surface.blit(img, rect)

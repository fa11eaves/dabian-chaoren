"""
Doodieman (大便超人) entity supporting all 13 extracted poses, squash-and-stretch,
rotation (backflips / rocket dive), straining wobble, and DIY plunger poop-gun overlay.
"""
import math
import random
import pygame
from src.assets_loader import AssetManager
from src.config import GROUND_Y, HERO_HOME_X, HERO_HOME_Y


class HeroEntity:
    def __init__(self, assets: AssetManager):
        self.assets = assets
        self.x = float(HERO_HOME_X)
        self.y = float(HERO_HOME_Y)
        self.pose = "hero_idle"
        self.flip_x = False
        self.angle = 0.0
        self.scale_x = 1.0
        self.scale_y = 1.0
        self.wobble_amp = 0.0
        self.show_gun = False
        self.gun_recoil = 0.0
        self.muzzle_flash_timer = 0.0
        self.idle_time = 0.0
        self.busy = False

    def reset_home(self):
        self.x = float(HERO_HOME_X)
        self.y = float(HERO_HOME_Y)
        self.pose = "hero_idle"
        self.flip_x = False
        self.angle = 0.0
        self.scale_x = 1.0
        self.scale_y = 1.0
        self.wobble_amp = 0.0
        self.show_gun = False
        self.gun_recoil = 0.0
        self.muzzle_flash_timer = 0.0
        self.busy = False

    def trigger_gun_recoil(self):
        self.gun_recoil = 14.0
        self.muzzle_flash_timer = 0.055

    def get_gun_muzzle_pos(self) -> tuple[float, float]:
        return self.x + 136.0 - self.gun_recoil, self.y - 116.0

    def get_rear_launch_pos(self) -> tuple[float, float]:
        """World coordinate of Doodieman's launch point in hero_moon / hero_squat."""
        return self.x + 64.0, self.y - 98.0

    def get_lying_launch_pos(self) -> tuple[float, float]:
        """World coordinate of Doodieman's upward-kick launch point in hero_lying."""
        return self.x + 76.0, self.y - 84.0

    def get_hand_launch_pos(self) -> tuple[float, float]:
        return self.x + 48.0, self.y - 128.0

    def update(self, dt: float):
        self.idle_time += dt
        if self.gun_recoil > 0:
            self.gun_recoil = max(0.0, self.gun_recoil - 95.0 * dt)
        if self.muzzle_flash_timer > 0:
            self.muzzle_flash_timer = max(0.0, self.muzzle_flash_timer - dt)

    def draw(self, surface: pygame.Surface, ox: int, oy: int):
        # 1. Ground shadow right under Doodieman on sidewalk
        air_h = max(0.0, GROUND_Y - self.y)
        sh_scale = max(0.35, 1.0 - air_h / 340.0)
        sh_w = int(112 * sh_scale)
        sh_h = int(22 * sh_scale)
        sh_surf = pygame.Surface((sh_w, sh_h), pygame.SRCALPHA)
        pygame.draw.ellipse(sh_surf, (20, 16, 14, int(90 * sh_scale)), (0, 0, sh_w, sh_h))
        surface.blit(sh_surf, (int(self.x) - sh_w // 2 + ox, int(GROUND_Y) - sh_h // 2 + oy - 2))

        # 2. Current pose sprite with subtle idle breathing
        spr = self.assets.get(self.pose)
        sx = self.scale_x
        sy = self.scale_y
        if not self.busy and self.pose == "hero_idle":
            breath = math.sin(self.idle_time * 3.8) * 0.024
            sx *= 1.0 - breath * 0.6
            sy *= 1.0 + breath

        w = max(8, int(spr.get_width() * sx))
        h = max(8, int(spr.get_height() * sy))
        img = pygame.transform.smoothscale(spr, (w, h))
        if self.flip_x:
            img = pygame.transform.flip(img, True, False)
        if abs(self.angle) > 0.3:
            img = pygame.transform.rotozoom(img, self.angle, 1.0)

        wx = random.uniform(-self.wobble_amp, self.wobble_amp) if self.wobble_amp > 0 else 0.0
        wy = random.uniform(-self.wobble_amp, self.wobble_amp) if self.wobble_amp > 0 else 0.0

        # Anchor at bottom-center when upright, center when rotated heavily
        if abs(self.angle) > 20.0:
            rect = img.get_rect(center=(int(self.x + wx) + ox, int(self.y - spr.get_height() * 0.48 + wy) + oy))
        else:
            rect = img.get_rect(midbottom=(int(self.x + wx) + ox, int(self.y + wy) + oy))
        surface.blit(img, rect)

        # 3. Optional oversized DIY Plunger Poop-Blaster overlay (Skill 8 / Skill 11)
        if self.show_gun:
            gun = self.assets.get("poop_gun")
            gx = int(self.x + 62 - self.gun_recoil + wx) + ox
            gy = int(self.y - 112 + wy) + oy
            grect = gun.get_rect(center=(gx, gy))
            surface.blit(gun, grect)

            if self.muzzle_flash_timer > 0:
                mx, my = self.get_gun_muzzle_pos()
                mx_i, my_i = int(mx) + ox, int(my) + oy
                pygame.draw.circle(surface, (255, 224, 64), (mx_i, my_i), 18)
                pygame.draw.circle(surface, (255, 255, 220), (mx_i, my_i), 10)
                pygame.draw.circle(surface, (24, 20, 20), (mx_i, my_i), 18, 2)

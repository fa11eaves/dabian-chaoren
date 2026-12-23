"""
Cartoon particle effects, screen shake, hit-stop, comic onomatopoeia popups,
explosion sprites, and ultimate cut-in banner.
"""
import math
import random
import pygame
from src.config import COLOR_BROWN, COLOR_INK, COLOR_ORANGE, COLOR_RED, COLOR_WHITE, COLOR_YELLOW, SCREEN_H, SCREEN_W, draw_outlined_text, get_font


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "radius", "color", "life", "max_life", "gravity", "kind", "outline")

    def __init__(self, x, y, vx, vy, radius, color, life, gravity=480.0, kind="circle", outline=True):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.radius = float(radius)
        self.color = color
        self.life = float(life)
        self.max_life = max(0.01, float(life))
        self.gravity = float(gravity)
        self.kind = kind
        self.outline = outline


class SpriteBurst:
    """Short-lived animated comic sprite burst (e.g. explosion_boom.png)."""

    def __init__(self, sprite: pygame.Surface, x: float, y: float, duration: float = 0.45, max_scale: float = 1.25):
        self.sprite = sprite
        self.x = x
        self.y = y
        self.duration = duration
        self.elapsed = 0.0
        self.max_scale = max_scale

    @property
    def alive(self) -> bool:
        return self.elapsed < self.duration

    def update(self, dt: float):
        self.elapsed += dt

    def draw(self, surface: pygame.Surface, ox: int, oy: int):
        t = min(1.0, self.elapsed / self.duration)
        if t < 0.25:
            sc = 0.35 + (t / 0.25) * (self.max_scale - 0.35)
        else:
            sc = self.max_scale * (1.0 - 0.22 * ((t - 0.25) / 0.75))
        alpha = int(255 * (1.0 - max(0.0, (t - 0.55) / 0.45)))
        w = max(8, int(self.sprite.get_width() * sc))
        h = max(8, int(self.sprite.get_height() * sc))
        img = pygame.transform.smoothscale(self.sprite, (w, h))
        img.set_alpha(alpha)
        rect = img.get_rect(center=(int(self.x) + ox, int(self.y) + oy))
        surface.blit(img, rect)


class FloatingText:
    def __init__(self, text: str, x: float, y: float, color=COLOR_YELLOW, size: int = 34, duration: float = 0.85):
        self.text = text
        self.x = float(x)
        self.y = float(y)
        self.vy = -78.0
        self.color = color
        self.size = size
        self.elapsed = 0.0
        self.duration = duration

    @property
    def alive(self) -> bool:
        return self.elapsed < self.duration

    def update(self, dt: float):
        self.elapsed += dt
        self.y += self.vy * dt
        self.vy *= max(0.0, 1.0 - 2.6 * dt)

    def draw(self, surface: pygame.Surface, ox: int, oy: int):
        t = min(1.0, self.elapsed / self.duration)
        # Pop-in scale curve
        pop = 1.25 - 0.25 * min(1.0, t / 0.2)
        font = get_font(max(14, int(self.size * pop)), bold=True)
        surf = font.render(self.text, True, self.color)
        out = font.render(self.text, True, COLOR_INK)
        alpha = int(255 * (1.0 - max(0.0, (t - 0.65) / 0.35)))
        surf.set_alpha(alpha)
        out.set_alpha(alpha)
        rect = surf.get_rect(center=(int(self.x) + ox, int(self.y) + oy))
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2), (-2, 2), (2, -2)):
            surface.blit(out, (rect.x + dx, rect.y + dy))
        surface.blit(surf, rect)


class EffectsManager:
    def __init__(self):
        self.particles: list[Particle] = []
        self.bursts: list[SpriteBurst] = []
        self.texts: list[FloatingText] = []
        self.bg_splats: list[tuple[pygame.Surface, tuple[int, int]]] = []

        self.shake_timer = 0.0
        self.shake_strength = 0.0
        self.shake_ox = 0
        self.shake_oy = 0

        self.hit_stop_timer = 0.0
        self.cutin_timer = 0.0
        self.cutin_text = ""

    def clear_bg_splats(self):
        self.bg_splats.clear()

    def add_bg_splat(self, decal: pygame.Surface, x: float, y: float, scale: float = 0.8):
        angle = random.uniform(-35, 35)
        w = max(24, int(decal.get_width() * scale))
        h = max(24, int(decal.get_height() * scale))
        spr = pygame.transform.rotozoom(pygame.transform.smoothscale(decal, (w, h)), angle, 1.0)
        spr.set_alpha(205)
        rect = spr.get_rect(center=(int(x), int(y)))
        self.bg_splats.append((spr, rect.topleft))
        if len(self.bg_splats) > 18:
            self.bg_splats.pop(0)

    def shake(self, strength: float = 10.0, duration: float = 0.25):
        self.shake_strength = max(self.shake_strength, strength)
        self.shake_timer = max(self.shake_timer, duration)

    def hit_stop(self, duration: float = 0.055):
        self.hit_stop_timer = max(self.hit_stop_timer, duration)

    def show_cutin(self, text: str, duration: float = 1.05):
        self.cutin_text = text
        self.cutin_timer = duration

    def add_text(self, text: str, x: float, y: float, color=COLOR_YELLOW, size: int = 34, duration: float = 0.85):
        self.texts.append(FloatingText(text, x, y, color=color, size=size, duration=duration))

    def add_explosion(self, boom_sprite: pygame.Surface, x: float, y: float, scale: float = 1.2):
        self.bursts.append(SpriteBurst(boom_sprite, x, y, duration=0.48, max_scale=scale))
        self.spawn_splat_particles(x, y, count=22, speed=360)
        # Smoke puffs
        for _ in range(14):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(60, 220)
            c = random.choice([(95, 88, 84), (138, 130, 122), (240, 168, 56)])
            self.particles.append(Particle(x, y, math.cos(ang) * spd, math.sin(ang) * spd - 40, random.uniform(10, 22), c, random.uniform(0.4, 0.75), gravity=-40))

    def spawn_splat_particles(self, x: float, y: float, count: int = 14, speed: float = 260.0):
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(speed * 0.35, speed)
            col = random.choice([COLOR_BROWN, (96, 56, 22), (148, 96, 46)])
            self.particles.append(
                Particle(x, y, math.cos(ang) * spd, math.sin(ang) * spd - 70, random.uniform(4.5, 10.5), col, random.uniform(0.35, 0.72), gravity=620.0)
            )

    def spawn_fart_cloud(self, x: float, y: float, vx_bias: float = -180.0, count: int = 10):
        for _ in range(count):
            vx = vx_bias + random.uniform(-65, 65)
            vy = random.uniform(-65, 55)
            col = random.choice([(156, 198, 78), (192, 214, 96), (134, 174, 62), (218, 228, 134)])
            self.particles.append(
                Particle(x, y, vx, vy, random.uniform(9, 19), col, random.uniform(0.32, 0.58), gravity=-45.0)
            )

    def spawn_stars(self, x: float, y: float, count: int = 10):
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(90, 240)
            col = random.choice([COLOR_YELLOW, COLOR_WHITE, COLOR_ORANGE])
            self.particles.append(
                Particle(x, y, math.cos(ang) * spd, math.sin(ang) * spd - 60, random.uniform(5, 9), col, random.uniform(0.4, 0.75), gravity=260.0, kind="star")
            )

    def spawn_clean_sparkles(self, x: float, y: float, count: int = 24):
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(50, 200)
            col = random.choice([(112, 218, 255), COLOR_WHITE, (186, 242, 255), COLOR_YELLOW])
            self.particles.append(
                Particle(x + random.uniform(-45, 45), y + random.uniform(-90, 90), math.cos(ang) * spd, math.sin(ang) * spd - 50, random.uniform(5, 10), col, random.uniform(0.45, 0.85), gravity=-35.0, kind="star")
            )

    def update(self, dt: float) -> bool:
        """Returns True if gameplay update should pause this frame due to hit-stop."""
        if self.hit_stop_timer > 0:
            self.hit_stop_timer = max(0.0, self.hit_stop_timer - dt)
            # Still allow slight camera shake during hit-stop!
            if self.shake_timer > 0:
                self.shake_ox = int(random.uniform(-self.shake_strength, self.shake_strength))
                self.shake_oy = int(random.uniform(-self.shake_strength, self.shake_strength))
            return True

        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            mag = self.shake_strength * min(1.0, self.shake_timer / 0.18 + 0.15)
            self.shake_ox = int(random.uniform(-mag, mag))
            self.shake_oy = int(random.uniform(-mag, mag))
            if self.shake_timer <= 0:
                self.shake_strength = 0.0
                self.shake_ox = 0
                self.shake_oy = 0

        if self.cutin_timer > 0:
            self.cutin_timer = max(0.0, self.cutin_timer - dt)

        alive_p = []
        for p in self.particles:
            p.life -= dt
            if p.life > 0:
                p.vy += p.gravity * dt
                p.x += p.vx * dt
                p.y += p.vy * dt
                alive_p.append(p)
        self.particles = alive_p

        for b in self.bursts:
            b.update(dt)
        self.bursts = [b for b in self.bursts if b.alive]

        for t in self.texts:
            t.update(dt)
        self.texts = [t for t in self.texts if t.alive]
        return False

    def draw_bg_splats(self, surface: pygame.Surface, ox: int, oy: int):
        for spr, (sx, sy) in self.bg_splats:
            surface.blit(spr, (sx + ox, sy + oy))

    def draw_foreground(self, surface: pygame.Surface, ox: int, oy: int):
        for b in self.bursts:
            b.draw(surface, ox, oy)

        for p in self.particles:
            ratio = max(0.0, p.life / p.max_life)
            rad = max(2, int(p.radius * (0.35 + 0.65 * ratio)))
            px, py = int(p.x) + ox, int(p.y) + oy
            if p.kind == "star":
                pts = []
                for i in range(10):
                    a = math.pi * i / 5.0 - math.pi / 2.0
                    rr = rad * (1.35 if i % 2 == 0 else 0.55)
                    pts.append((px + math.cos(a) * rr, py + math.sin(a) * rr))
                pygame.draw.polygon(surface, p.color, pts)
                pygame.draw.polygon(surface, COLOR_INK, pts, 2)
            else:
                pygame.draw.circle(surface, p.color, (px, py), rad)
                if p.outline and rad >= 4:
                    pygame.draw.circle(surface, COLOR_INK, (px, py), rad, 2)

        for txt in self.texts:
            txt.draw(surface, ox, oy)

        # Ultimate skill anime/comic cut-in banner
        if self.cutin_timer > 0:
            overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            overlay.fill((15, 10, 10, 120))
            surface.blit(overlay, (0, 0))
            banner_rect = pygame.Rect(0, SCREEN_H // 2 - 62, SCREEN_W, 114)
            pygame.draw.rect(surface, COLOR_RED, banner_rect)
            pygame.draw.line(surface, COLOR_YELLOW, (0, banner_rect.top), (SCREEN_W, banner_rect.top), 6)
            pygame.draw.line(surface, COLOR_YELLOW, (0, banner_rect.bottom), (SCREEN_W, banner_rect.bottom), 6)
            draw_outlined_text(surface, self.cutin_text, get_font(54, bold=True), COLOR_YELLOW, (SCREEN_W // 2, SCREEN_H // 2 - 6), COLOR_INK, 4)

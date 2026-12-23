"""
Projectiles system: normal/fastball/arc/giant poop projectiles,
multi-bounce elastic poop (弹力屎), and sticky countdown mine (屎雷).
"""
import math
import random
import pygame
from src.assets_loader import AssetManager
from src.audio import AudioManager
from src.config import COLOR_INK, COLOR_RED, COLOR_WHITE, COLOR_YELLOW, GROUND_Y, SCREEN_W, draw_outlined_text, get_font
from src.engine.particles import EffectsManager
from src.entities.doll import VoodooDoll


class Projectile:
    def __init__(
        self,
        sprite_key: str,
        x: float,
        y: float,
        vx: float,
        vy: float,
        gravity: float = 780.0,
        spin_speed: float = 420.0,
        scale: float = 1.0,
        impulse: float = 5.5,
        heavy: bool = False,
        kind: str = "normal",
        max_bounces: int = 0,
        fuse_time: float = 1.65,
        hit_word: str = "啪！",
    ):
        self.sprite_key = sprite_key
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.gravity = float(gravity)
        self.spin_speed = float(spin_speed)
        self.angle = 0.0
        self.scale = float(scale)
        self.impulse = float(impulse)
        self.heavy = heavy
        self.kind = kind  # "normal" | "giant" | "bouncy" | "bomb"
        self.max_bounces = max_bounces
        self.bounces = 0
        self.hit_cooldown = 0.0
        self.alive = True
        self.hit_word = hit_word

        # Bomb-specific state
        self.stuck_to_doll = False
        self.stuck_offset = (0.0, 0.0)
        self.fuse_timer = fuse_time
        self.last_tick_int = int(math.ceil(fuse_time)) + 1

    def update(self, dt: float, doll: VoodooDoll, assets: AssetManager, audio: AudioManager, fx: EffectsManager):
        if not self.alive:
            return
        if self.hit_cooldown > 0:
            self.hit_cooldown = max(0.0, self.hit_cooldown - dt)

        # Sticky ticking bomb attached to the swinging doll
        if self.kind == "bomb" and self.stuck_to_doll:
            dx, dy = doll.get_hit_center()
            self.x = dx + self.stuck_offset[0]
            self.y = dy + self.stuck_offset[1]
            self.fuse_timer -= dt
            cur_int = int(math.ceil(self.fuse_timer))
            if cur_int < self.last_tick_int and cur_int >= 1:
                self.last_tick_int = cur_int
                audio.play("fuse_tick", 0.8)
                doll.set_scared(0.5)
                fx.add_text(str(cur_int), self.x, self.y - 44, COLOR_YELLOW if cur_int > 1 else COLOR_RED, 38, 0.42)
            if self.fuse_timer <= 0:
                self._detonate(doll, assets, audio, fx)
            return

        # Standard flight integration
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.spin_speed * dt

        # Check collision with swinging doll
        doll_x, doll_y = doll.get_hit_center()
        hit_r = 78.0 if self.kind == "giant" else 56.0
        dist = math.hypot(self.x - doll_x, self.y - doll_y)

        if dist <= hit_r and self.hit_cooldown <= 0:
            if self.kind == "bomb":
                self.stuck_to_doll = True
                self.stuck_offset = (random.uniform(-14, 14), random.uniform(-18, 12))
                audio.play("splat", 0.75)
                doll.set_scared(self.fuse_timer + 0.2)
                fx.add_text("粘住了！", doll_x, doll_y - 70, COLOR_YELLOW, 30, 0.7)
                return

            if self.kind == "bouncy":
                self._hit_doll(doll, assets, audio, fx, play_boing=True)
                self.hit_cooldown = 0.24
                self.bounces += 1
                # Elastic ricochet off the doll toward left/up so it bounces wildly!
                self.vx = -abs(self.vx) * 0.92 if self.vx > 0 else abs(self.vx) * 0.92
                if abs(self.vx) < 320:
                    self.vx = -420.0 if self.vx <= 0 else 420.0
                self.vy = random.uniform(-520.0, -340.0)
                if self.bounces >= self.max_bounces:
                    self.alive = False
                return

            # Normal or Giant impact
            self._hit_doll(doll, assets, audio, fx, play_boing=False)
            self.alive = False
            return

        # Bouncy wall/floor/ceiling collisions for Skill 9「弹力屎」
        if self.kind == "bouncy":
            bounced = False
            dx, dy = doll.get_hit_center()
            if self.y >= GROUND_Y - 22:
                self.y = GROUND_Y - 22
                # Aim bounce cleanly upward toward the swinging doll for comedic multi-hits!
                flight_t = 0.40
                self.vx = max(-720.0, min(720.0, (dx - self.x) / flight_t))
                self.vy = (dy - self.y - 0.5 * self.gravity * flight_t * flight_t) / flight_t
                self.vy = min(-420.0, max(-820.0, self.vy))
                bounced = True
            elif self.y <= 55:
                self.y = 55
                self.vy = abs(self.vy) * 0.85
                bounced = True
            if self.x <= 40:
                self.x = 40
                flight_t = 0.48
                self.vx = max(460.0, (dx - self.x) / flight_t)
                self.vy = (dy - self.y - 0.5 * self.gravity * flight_t * flight_t) / flight_t
                bounced = True
            elif self.x >= SCREEN_W - 40:
                self.x = SCREEN_W - 40
                flight_t = 0.45
                self.vx = min(-420.0, (dx - self.x) / flight_t)
                self.vy = (dy - self.y - 0.5 * self.gravity * flight_t * flight_t) / flight_t
                bounced = True

            if bounced:
                self.bounces += 1
                audio.play("boing", 0.82)
                fx.add_text("弹！", self.x, self.y - 24, COLOR_YELLOW, 28, 0.5)
                fx.spawn_splat_particles(self.x, self.y, count=6, speed=180)
                if self.bounces >= self.max_bounces:
                    self.alive = False
            return

        # Out-of-bounds cleanup
        if self.x < -160 or self.x > SCREEN_W + 180 or self.y > GROUND_Y + 90:
            if self.y >= GROUND_Y - 12 and 60 < self.x < SCREEN_W - 60:
                audio.play("splat", 0.5)
                fx.spawn_splat_particles(self.x, GROUND_Y - 8, count=8, speed=180)
                fx.add_bg_splat(assets.get("splat_decal"), self.x, GROUND_Y - 8, scale=0.65)
            self.alive = False

    def _hit_doll(self, doll: VoodooDoll, assets: AssetManager, audio: AudioManager, fx: EffectsManager, play_boing: bool):
        dx, dy = doll.get_hit_center()
        imp_dir = 1.0 if self.vx >= 0 else -0.85
        doll.on_hit(impulse=self.impulse * imp_dir, heavy=self.heavy, add_splats=3 if self.heavy else 1)

        if play_boing:
            audio.play("boing", 0.9)
        audio.play("splat", 0.9 if not self.heavy else 1.0)
        if self.heavy:
            audio.play("boom", 0.85)
            fx.hit_stop(0.065)
            fx.shake(15.0, 0.36)
            fx.add_explosion(assets.get("explosion_boom"), dx, dy, scale=1.15)
            fx.spawn_stars(dx, dy - 30, count=14)
        else:
            fx.shake(5.5, 0.16)
            fx.spawn_splat_particles(dx, dy, count=14, speed=270)

        fx.add_bg_splat(assets.get("splat_decal"), dx + random.uniform(-35, 45), dy + random.uniform(-35, 35), scale=1.05 if self.heavy else 0.72)
        fx.add_text(self.hit_word, dx + random.uniform(-25, 25), dy - 52, COLOR_YELLOW if not self.heavy else (255, 110, 40), 44 if self.heavy else 32, 0.78)

    def _detonate(self, doll: VoodooDoll, assets: AssetManager, audio: AudioManager, fx: EffectsManager):
        self.alive = False
        dx, dy = doll.get_hit_center()
        audio.play("boom", 1.0)
        doll.on_hit(impulse=11.5, heavy=True, add_splats=4, force_recovery="doll_ko")
        fx.hit_stop(0.075)
        fx.shake(18.0, 0.42)
        fx.add_explosion(assets.get("explosion_boom"), dx, dy, scale=1.45)
        fx.spawn_stars(dx, dy - 20, count=18)
        fx.add_bg_splat(assets.get("splat_decal"), dx, dy, scale=1.2)
        fx.add_text("轰隆！！", dx, dy - 75, COLOR_RED, 48, 0.95)

    def draw(self, surface: pygame.Surface, ox: int, oy: int):
        if not self.alive:
            return
        spr = self.assets_sprite_cache if hasattr(self, "assets_sprite_cache") else None
        _ = spr  # Rendered via ProjectileManager which passes assets

    def draw_with_assets(self, surface: pygame.Surface, assets: AssetManager, ox: int, oy: int):
        if not self.alive:
            return
        spr = assets.get(self.sprite_key)
        sc = self.scale
        if self.kind == "bomb" and self.stuck_to_doll:
            # Pulsing danger scale before explosion
            sc *= 1.0 + 0.14 * abs(math.sin(self.fuse_timer * 14.0))
        w = max(8, int(spr.get_width() * sc))
        h = max(8, int(spr.get_height() * sc))
        img = pygame.transform.smoothscale(spr, (w, h))
        if abs(self.angle) > 0.5 and not self.stuck_to_doll:
            img = pygame.transform.rotozoom(img, -self.angle, 1.0)
        rect = img.get_rect(center=(int(self.x) + ox, int(self.y) + oy))
        surface.blit(img, rect)

        if self.kind == "bomb" and self.stuck_to_doll and int(self.fuse_timer * 12) % 2 == 0:
            pygame.draw.circle(surface, (255, 60, 40), rect.center, 14, 3)


class ProjectileManager:
    def __init__(self, assets: AssetManager, audio: AudioManager, fx: EffectsManager):
        self.assets = assets
        self.audio = audio
        self.fx = fx
        self.items: list[Projectile] = []

    def spawn(self, proj: Projectile):
        self.items.append(proj)

    def clear(self):
        self.items.clear()

    def update(self, dt: float, doll: VoodooDoll):
        for p in self.items:
            p.update(dt, doll, self.assets, self.audio, self.fx)
        self.items = [p for p in self.items if p.alive]

    def draw(self, surface: pygame.Surface, ox: int, oy: int):
        for p in self.items:
            p.draw_with_assets(surface, self.assets, ox, oy)

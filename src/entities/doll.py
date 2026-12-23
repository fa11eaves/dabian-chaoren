"""
Hanging Voodoo Doll (小布偶) entity with damped pendulum physics, 9 expressive states,
rotating chest name-tag, and persistent local-space splat decals.
"""
import math
import random
import pygame
from src.assets_loader import AssetManager
from src.config import BEAM_ANCHOR_X, BEAM_ANCHOR_Y, COLOR_INK, DOLL_ROPE_LEN, get_font
from src.engine.physics import PendulumPhysics


class VoodooDoll:
    def __init__(self, assets: AssetManager, name: str = "倒霉蛋", anchor_x: float = BEAM_ANCHOR_X, anchor_y: float = BEAM_ANCHOR_Y):
        self.assets = assets
        self.name = name or "倒霉蛋"
        self.anchor_x = float(anchor_x)
        self.anchor_y = float(anchor_y)
        self.physics = PendulumPhysics(gravity_over_len=27.0, damping=2.3, max_angle_deg=68.0)

        self.state = "doll_idle"
        self.hit_count = 0
        self.state_timer = 0.0
        self.recovery_state = "doll_idle"
        self.locked_state: str | None = None
        self.shake_timer = 0.0

        # Persistent brown splat decals stored in doll-local offsets relative to doll center
        self.local_splats: list[tuple[float, float, float, float]] = []

    def set_anchor(self, x: float, y: float):
        self.anchor_x = float(x)
        self.anchor_y = float(y)

    def set_name(self, name: str):
        cleaned = name.strip()
        self.name = cleaned[:8] if cleaned else "倒霉蛋"

    def clean(self):
        self.hit_count = 0
        self.local_splats.clear()
        self.state = "doll_idle"
        self.recovery_state = "doll_idle"
        self.locked_state = None
        self.state_timer = 0.0
        self.physics.apply_impulse(random.choice([-1.8, 1.8]))

    def set_temporary_state(self, state: str, duration: float = 0.65, recovery: str | None = None):
        self.state = state
        self.state_timer = duration
        if recovery is not None:
            self.recovery_state = recovery

    def set_scared(self, duration: float = 0.8):
        if self.state not in ("doll_ko", "doll_upside_down"):
            self.state = "doll_scared"
            self.state_timer = max(self.state_timer, duration)

    def on_hit(
        self,
        impulse: float = 5.5,
        heavy: bool = False,
        add_splats: int = 1,
        force_recovery: str | None = None,
    ):
        self.hit_count += 1
        self.physics.apply_impulse(impulse)
        self.shake_timer = 0.22 if heavy else 0.14

        # Add splat decals onto doll body in local coordinates
        for _ in range(add_splats):
            dx = random.uniform(-34, 34)
            dy = random.uniform(-55, 65)
            sc = random.uniform(0.45, 0.82) if not heavy else random.uniform(0.68, 1.05)
            ang = random.uniform(-40, 40)
            self.local_splats.append((dx, dy, sc, ang))
        if len(self.local_splats) > 20:
            self.local_splats = self.local_splats[-20:]

        # Immediate hit reaction state
        self.state = "doll_hit_hard" if heavy else "doll_hit_right"
        self.state_timer = 0.55 if heavy else 0.36

        # Determine expressive post-hit recovery state
        if force_recovery:
            self.recovery_state = force_recovery
        elif self.hit_count >= 12:
            self.recovery_state = random.choice(["doll_ko", "doll_messy", "doll_dizzy"])
        elif self.hit_count >= 5:
            self.recovery_state = random.choice(["doll_messy", "doll_dizzy", "doll_angry"])
        else:
            self.recovery_state = random.choice(["doll_dizzy", "doll_angry", "doll_scared"])

    def get_hit_center(self) -> tuple[float, float]:
        """Approximate world (x, y) center of the swinging doll torso/head."""
        L = DOLL_ROPE_LEN + 150.0
        # Positive theta swings right (+x)
        cx = self.anchor_x + math.sin(self.physics.theta) * L
        cy = self.anchor_y + math.cos(self.physics.theta) * L
        return cx, cy

    def get_head_top_pos(self) -> tuple[float, float]:
        L = DOLL_ROPE_LEN + 88.0
        cx = self.anchor_x + math.sin(self.physics.theta) * L
        cy = self.anchor_y + math.cos(self.physics.theta) * L
        return cx, cy

    def update(self, dt: float):
        self.physics.update(dt)
        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
        if self.state_timer > 0:
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = self.locked_state if self.locked_state else self.recovery_state

    def _draw_name_tag(self, target: pygame.Surface, cx: int, cy: int):
        """Draw classic pinned white paper name-tag with player's custom name."""
        font = get_font(18 if len(self.name) <= 4 else 14, bold=True)
        txt = font.render(self.name, True, COLOR_INK)
        pad_x, pad_y = 8, 4
        tw = max(48, txt.get_width() + pad_x * 2)
        th = txt.get_height() + pad_y * 2
        tag_rect = pygame.Rect(cx - tw // 2, cy - th // 2, tw, th)

        # Slightly tilted crisp paper slip
        tag_surf = pygame.Surface((tw + 6, th + 6), pygame.SRCALPHA)
        pygame.draw.rect(tag_surf, (255, 252, 240), (3, 3, tw, th), border_radius=3)
        pygame.draw.rect(tag_surf, COLOR_INK, (3, 3, tw, th), width=2, border_radius=3)
        # Tiny silver safety pin bar at top center
        pygame.draw.line(tag_surf, (130, 140, 152), (tw // 2 - 7, 3), (tw // 2 + 13, 3), 3)
        pygame.draw.circle(tag_surf, COLOR_INK, (tw // 2 - 7, 3), 2)
        tag_surf.blit(txt, (3 + (tw - txt.get_width()) // 2, 3 + (th - txt.get_height()) // 2))
        rot_tag = pygame.transform.rotozoom(tag_surf, -3.5, 1.0)
        target.blit(rot_tag, rot_tag.get_rect(center=tag_rect.center))

    def draw(self, surface: pygame.Surface, ox: int, oy: int):
        spr = self.assets.get(self.state)
        pivot_x, pivot_y = self.assets.get_doll_anchor(self.state)
        sw, sh = spr.get_size()

        # Compose doll + local splats + chest name-tag on a clean buffer before pendulum rotation
        buf = spr.copy()

        # Overlay splat decals only onto visible opaque doll pixels (or nicely centered on torso/face)
        decal_src = self.assets.get("splat_decal")
        body_cx = sw // 2
        body_cy = int(sh * 0.56)
        if self.state != "doll_messy":
            for ldx, ldy, sc, ang in self.local_splats:
                dw = max(16, int(decal_src.get_width() * sc))
                dh = max(16, int(decal_src.get_height() * sc))
                d_img = pygame.transform.rotozoom(pygame.transform.smoothscale(decal_src, (dw, dh)), ang, 1.0)
                buf.blit(d_img, d_img.get_rect(center=(int(body_cx + ldx), int(body_cy + ldy))))

        # Draw pinned custom name tag onto belly/chest (adjust y for upside_down)
        tag_y = int(sh * 0.44) if self.state == "doll_upside_down" else int(sh * 0.58)
        tag_x = sw // 2 + (8 if self.state in ("doll_hit_right", "doll_hit_hard") else 0)
        self._draw_name_tag(buf, tag_x, tag_y)

        # Compute world attachment point at end of short connecting rope
        theta = self.physics.theta
        # Note: pygame.transform.rotozoom rotates counter-clockwise for positive angle!
        # Positive theta swings right (+x), which corresponds to CCW rotation (+angle_deg) around top pivot!
        angle_deg = math.degrees(theta)
        # Some hit poses already lean strongly in their drawn art; damp visual rotation slightly so they look natural
        if self.state in ("doll_hit_right", "doll_hit_hard"):
            angle_deg *= 0.45

        jx = random.uniform(-3.5, 3.5) if self.shake_timer > 0 else 0.0
        jy = random.uniform(-3.5, 3.5) if self.shake_timer > 0 else 0.0

        anchor_x = self.anchor_x + ox
        anchor_y = self.anchor_y + oy

        rope_end_x = anchor_x + math.sin(theta) * DOLL_ROPE_LEN + jx
        rope_end_y = anchor_y + math.cos(theta) * DOLL_ROPE_LEN + jy

        # Draw sturdy hemp connecting rope from wooden beam to doll's top rope
        pygame.draw.line(surface, COLOR_INK, (anchor_x, anchor_y), (rope_end_x, rope_end_y), 9)
        pygame.draw.line(surface, (186, 142, 86), (anchor_x, anchor_y), (rope_end_x, rope_end_y), 5)
        # Rope knot loop wrapping the beam cleanly
        pygame.draw.rect(surface, (186, 142, 86), (int(anchor_x) - 8, int(anchor_y) - 10, 16, 14), border_radius=4)
        pygame.draw.rect(surface, COLOR_INK, (int(anchor_x) - 8, int(anchor_y) - 10, 16, 14), width=2, border_radius=4)

        # Rotate doll sprite accurately around its top-rope pivot (pivot_x, pivot_y)
        rot_surf = pygame.transform.rotozoom(buf, angle_deg, 1.0)
        # Offset from sprite center to top-rope pivot in original coords
        dx = pivot_x - sw / 2.0
        dy = pivot_y - sh / 2.0
        # Rotate (dx, dy) CCW in pygame y-down screen coords:
        rad = math.radians(-angle_deg)
        rdx = dx * math.cos(rad) - dy * math.sin(rad)
        rdy = dx * math.sin(rad) + dy * math.cos(rad)

        center_x = rope_end_x - rdx
        center_y = rope_end_y - rdy
        surface.blit(rot_surf, rot_surf.get_rect(center=(int(center_x), int(center_y))))

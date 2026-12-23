"""
All 18 authentic 4399 《大便超人》 skills (Classic 1-11 upgraded with dedicated poses
+ 7 Original Expansion Moves 12-18 with interactive stage props).
"""
import math
import random
from dataclasses import dataclass
from typing import Callable

from src.assets_loader import AssetManager
from src.audio import AudioManager
from src.config import COLOR_GREEN, COLOR_ORANGE, COLOR_RED, COLOR_WHITE, COLOR_YELLOW, GROUND_Y, HERO_HOME_X, HERO_HOME_Y
from src.engine.particles import EffectsManager
from src.engine.tween import Timeline, ease_in_out_quad, ease_in_quad, ease_out_back, ease_out_bounce, ease_out_quad, lerp, linear
from src.entities.doll import VoodooDoll
from src.entities.hero import HeroEntity
from src.entities.projectile import Projectile, ProjectileManager
from src.entities.stage_prop import StageProp, StagePropManager


@dataclass(frozen=True)
class SkillInfo:
    skill_id: int
    name: str
    short_label: str
    key_hint: str
    page: int  # 0 = Classic 1-11, 1 = Expansion 12-18
    builder: Callable[["SkillContext"], Timeline]


class SkillContext:
    def __init__(
        self,
        hero: HeroEntity,
        doll: VoodooDoll,
        projectiles: ProjectileManager,
        stage_props: StagePropManager,
        assets: AssetManager,
        audio: AudioManager,
        fx: EffectsManager,
    ):
        self.hero = hero
        self.doll = doll
        self.projectiles = projectiles
        self.stage_props = stage_props
        self.assets = assets
        self.audio = audio
        self.fx = fx

    def set_pose(self, preferred: str, fallback: str = "hero_idle"):
        self.hero.pose = preferred if self.assets.has(preferred) else fallback

    def aim_velocity(self, sx: float, sy: float, tx: float, ty: float, flight_t: float, gravity: float) -> tuple[float, float]:
        vx = (tx - sx) / max(0.08, flight_t)
        vy = (ty - sy - 0.5 * gravity * flight_t * flight_t) / max(0.08, flight_t)
        return vx, vy


def _finish_hero(ctx: SkillContext):
    ctx.hero.reset_home()
    ctx.stage_props.clear()


# ============================================================================
# PAGE 1: CLASSIC 1 ~ 11 SKILLS (Upgraded with dedicated original action poses!)
# ============================================================================

# 1. 空翻屎: Tucked cannonball 720° backflip using hero_flip!
def _skill_1_backflip(ctx: SkillContext) -> Timeline:
    h, d, p, a, fx = ctx.hero, ctx.doll, ctx.projectiles, ctx.audio, ctx.fx
    tl = Timeline(1.55, on_finish=lambda: _finish_hero(ctx))

    tl.at(0.0, lambda: (ctx.set_pose("hero_squat"), setattr(h, "scale_x", 1.15), setattr(h, "scale_y", 0.85), d.set_scared(0.7)))
    tl.at(0.16, lambda: (ctx.set_pose("hero_flip", "hero_jump"), setattr(h, "scale_x", 1.0), setattr(h, "scale_y", 1.0), a.play("whoosh", 0.9)))

    def jump_arc(t: float):
        h.x = lerp(HERO_HOME_X, HERO_HOME_X + 72, t)
        h.y = HERO_HOME_Y - math.sin(t * math.pi) * 225.0
        h.angle = t * 720.0

    tl.tween(0.16, 0.72, jump_arc, ease=linear)

    def fire_apex():
        sx, sy = h.x + 18, h.y - 85
        tx, ty = d.get_hit_center()
        vx, vy = ctx.aim_velocity(sx, sy, tx, ty - 15, 0.40, 760.0)
        a.play("fart_pop", 0.9)
        fx.spawn_fart_cloud(sx - 10, sy, vx_bias=-120, count=8)
        fx.add_text("空翻屎！", sx, sy - 50, COLOR_YELLOW, 30, 0.65)
        p.spawn(Projectile("poop_normal", sx, sy, vx, vy, gravity=760.0, impulse=6.2, hit_word="正中面门！"))

    tl.at(0.48, fire_apex)
    tl.at(0.88, lambda: (setattr(h, "angle", 0.0), setattr(h, "y", HERO_HOME_Y), ctx.set_pose("hero_thumbsup"), setattr(h, "scale_x", 1.18), setattr(h, "scale_y", 0.84)))
    tl.tween(0.90, 0.25, lambda t: (setattr(h, "scale_x", lerp(1.18, 1.0, t)), setattr(h, "scale_y", lerp(0.84, 1.0, t))), ease=ease_out_back)
    tl.tween(1.15, 0.35, lambda t: setattr(h, "x", lerp(HERO_HOME_X + 72, HERO_HOME_X, t)), ease=ease_out_quad)
    return tl


# 2. 躺屎: Uses dedicated hero_lying pose (hands behind head, cheeky leg-up kick!)
def _skill_2_lying(ctx: SkillContext) -> Timeline:
    h, d, p, a, fx = ctx.hero, ctx.doll, ctx.projectiles, ctx.audio, ctx.fx
    tl = Timeline(1.55, on_finish=lambda: _finish_hero(ctx))

    tl.at(0.0, lambda: (ctx.set_pose("hero_lying", "hero_squat"), a.play("whoosh", 0.7), d.set_scared(0.85), fx.add_text("悠闲躺射~", h.x, h.y - 165, COLOR_WHITE, 26, 0.55)))
    tl.at(0.24, lambda: setattr(h, "wobble_amp", 2.8))

    def fire_lying():
        h.wobble_amp = 0.0
        sx, sy = h.x + 86, HERO_HOME_Y - 78
        tx, ty = d.get_hit_center()
        vx, vy = ctx.aim_velocity(sx, sy, tx, ty, 0.31, 300.0)
        a.play("fart_pop", 1.0)
        fx.spawn_fart_cloud(sx - 12, sy, vx_bias=150, count=10)
        fx.shake(5.5, 0.14)
        p.spawn(Projectile("poop_normal", sx, sy, vx, vy, gravity=300.0, spin_speed=780.0, scale=1.15, impulse=7.6, hit_word="躺射暴击！"))

    tl.at(0.54, fire_lying)
    tl.tween(0.54, 0.22, lambda t: setattr(h, "x", lerp(HERO_HOME_X, HERO_HOME_X - 30, t)), ease=ease_out_quad)
    tl.tween(0.95, 0.30, lambda t: setattr(h, "x", lerp(HERO_HOME_X - 30, HERO_HOME_X, t)), ease=ease_out_back)
    tl.at(1.22, lambda: ctx.set_pose("hero_thumbsup"))
    return tl


# 3. 命中屎: Classic signature 4399 direct precision shot from iconic hero_moon pose
def _skill_3_direct(ctx: SkillContext) -> Timeline:
    h, d, p, a, fx = ctx.hero, ctx.doll, ctx.projectiles, ctx.audio, ctx.fx
    tl = Timeline(1.30, on_finish=lambda: _finish_hero(ctx))

    tl.at(0.0, lambda: (ctx.set_pose("hero_moon"), setattr(h, "wobble_amp", 2.2), d.set_scared(0.65)))

    def shoot():
        h.wobble_amp = 0.0
        h.scale_x, h.scale_y = 1.12, 0.90
        sx, sy = h.get_rear_launch_pos()
        tx, ty = d.get_hit_center()
        vx, vy = ctx.aim_velocity(sx, sy, tx, ty - 18, 0.30, 260.0)
        a.play("fart_pop", 0.95)
        fx.spawn_fart_cloud(sx, sy, vx_bias=160, count=9)
        p.spawn(Projectile("poop_normal", sx, sy, vx, vy, gravity=260.0, spin_speed=620.0, scale=1.08, impulse=6.6, hit_word="正中红心！"))

    tl.at(0.32, shoot)
    tl.tween(0.34, 0.22, lambda t: (setattr(h, "scale_x", lerp(1.12, 1.0, t)), setattr(h, "scale_y", lerp(0.90, 1.0, t))), ease=ease_out_back)
    tl.at(0.85, lambda: ctx.set_pose("hero_thumbsup"))
    return tl


# 4. 巨屎: Uses dedicated red-faced straining hero_strain pose before launching giant poop!
def _skill_4_giant(ctx: SkillContext) -> Timeline:
    h, d, p, a, fx = ctx.hero, ctx.doll, ctx.projectiles, ctx.audio, ctx.fx
    tl = Timeline(2.25, on_finish=lambda: _finish_hero(ctx))

    tl.at(0.0, lambda: (ctx.set_pose("hero_strain", "hero_squat"), setattr(h, "wobble_amp", 4.8), a.play("belly_rumble", 0.92), d.set_scared(1.6), fx.add_text("蓄力发功！！", h.x, h.y - 220, COLOR_YELLOW, 34, 0.85)))
    tl.at(0.24, lambda: (a.play("fart_pop", 0.65), fx.spawn_stars(h.x, h.y - 115, count=8), fx.shake(3.5, 0.35)))
    tl.at(0.56, lambda: (setattr(h, "wobble_amp", 7.5), fx.spawn_stars(h.x, h.y - 115, count=12), fx.spawn_fart_cloud(h.x, h.y - 60, vx_bias=0, count=10), fx.shake(5.5, 0.35)))
    tl.at(0.88, lambda: (ctx.set_pose("hero_moon"), setattr(h, "wobble_amp", 5.5)))

    def fire_giant():
        h.wobble_amp = 0.0
        sx, sy = h.get_rear_launch_pos()
        tx, ty = d.get_hit_center()
        vx, vy = ctx.aim_velocity(sx, sy, tx, ty, 0.45, 520.0)
        a.play("fart_rocket", 0.95)
        fx.spawn_fart_cloud(sx, sy, vx_bias=200, count=16)
        fx.shake(8.0, 0.25)
        fx.add_text("超级巨屎！！", sx + 60, sy - 80, COLOR_ORANGE, 40, 0.85)
        p.spawn(Projectile("poop_giant", sx, sy, vx, vy, gravity=520.0, spin_speed=220.0, scale=0.95, impulse=12.5, heavy=True, kind="giant", hit_word="泰山压顶！！"))

    tl.at(1.02, fire_giant)
    tl.tween(1.02, 0.28, lambda t: setattr(h, "x", lerp(HERO_HOME_X, HERO_HOME_X - 42, t)), ease=ease_out_quad)
    tl.tween(1.45, 0.45, lambda t: setattr(h, "x", lerp(HERO_HOME_X - 42, HERO_HOME_X, t)), ease=ease_out_quad)
    tl.at(1.75, lambda: ctx.set_pose("hero_cheer"))
    return tl


# 5. 屁冲天撞: Uses dedicated Superman flying hero_rocket pose!
def _skill_5_rocket_charge(ctx: SkillContext) -> Timeline:
    h, d, a, fx = ctx.hero, ctx.doll, ctx.audio, ctx.fx
    tl = Timeline(1.85, on_finish=lambda: _finish_hero(ctx))

    tl.at(0.0, lambda: (ctx.set_pose("hero_strain", "hero_squat"), setattr(h, "wobble_amp", 3.8), d.set_scared(1.1)))
    tl.at(0.32, lambda: (ctx.set_pose("hero_rocket", "hero_jump"), setattr(h, "wobble_amp", 0.0), a.play("fart_rocket", 1.0), fx.add_text("屁冲天撞！！", h.x + 30, h.y - 180, COLOR_YELLOW, 36, 0.75)))

    def dash(t: float):
        tx, ty = d.get_hit_center()
        h.x = lerp(HERO_HOME_X, tx - 35, t)
        h.y = lerp(HERO_HOME_Y - 25, ty + 65, t)
        if random.random() < 0.85:
            fx.spawn_fart_cloud(h.x - 75, h.y - 75, vx_bias=-280, count=2)

    tl.tween(0.32, 0.42, dash, ease=ease_in_quad)

    def impact():
        tx, ty = d.get_hit_center()
        a.play("hit_slap", 1.0)
        a.play("boom", 0.85)
        d.on_hit(impulse=12.8, heavy=True, add_splats=2, force_recovery="doll_dizzy")
        fx.hit_stop(0.07)
        fx.shake(16.0, 0.35)
        fx.add_explosion(ctx.assets.get("explosion_boom"), tx, ty, scale=1.15)
        fx.spawn_stars(tx, ty - 25, count=16)
        fx.add_text("咚！！", tx + 10, ty - 70, COLOR_RED, 48, 0.85)

    tl.at(0.74, impact)

    def rebound(t: float):
        ctx.set_pose("hero_flip", "hero_jump")
        tx, _ = d.get_hit_center()
        h.x = lerp(tx - 35, HERO_HOME_X, t)
        h.y = HERO_HOME_Y - math.sin(t * math.pi) * 185.0
        h.angle = t * 360.0

    tl.tween(0.76, 0.68, rebound, ease=ease_out_quad)
    tl.at(1.44, lambda: (setattr(h, "angle", 0.0), setattr(h, "y", HERO_HOME_Y), ctx.set_pose("hero_cheer")))
    return tl


# 6. 上头干屎: Uses dedicated smug hero_sit sitting right on the doll's head!
def _skill_6_head_stomp(ctx: SkillContext) -> Timeline:
    h, d, a, fx = ctx.hero, ctx.doll, ctx.audio, ctx.fx
    tl = Timeline(2.35, on_finish=lambda: _finish_hero(ctx))

    tl.at(0.0, lambda: (ctx.set_pose("hero_run"), a.play("whoosh", 0.75), d.set_scared(1.6)))
    tl.tween(0.0, 0.34, lambda t: setattr(h, "x", lerp(HERO_HOME_X, 465, t)), ease=linear)
    tl.at(0.34, lambda: (ctx.set_pose("hero_jump"), a.play("whoosh", 0.85)))

    def jump_to_head(t: float):
        hx, hy = d.get_head_top_pos()
        h.x = lerp(465, hx, t)
        h.y = lerp(HERO_HOME_Y, hy + 30, t) - math.sin(t * math.pi) * 145.0

    tl.tween(0.34, 0.34, jump_to_head, ease=ease_out_quad)

    words = ["骑脸！", "糊头！", "坐稳了！", "干翻你！"]
    for i, word in enumerate(words):
        t0 = 0.70 + i * 0.26

        def do_stomp(idx=i, w=word):
            hx, hy = d.get_head_top_pos()
            ctx.set_pose("hero_sit", "hero_squat")
            h.x = hx
            h.y = hy + 30
            h.scale_x, h.scale_y = 1.15, 0.85
            a.play("hit_slap", 0.9)
            a.play("splat", 0.85)
            d.on_hit(impulse=(3.2 if idx % 2 == 0 else -3.2) + (6.0 if idx == 3 else 0.0), heavy=(idx == 3), add_splats=1, force_recovery="doll_upside_down" if idx == 3 else "doll_dizzy")
            fx.spawn_splat_particles(hx, hy + 30, count=10, speed=240)
            fx.shake(7.0 if idx == 3 else 4.0, 0.14)
            fx.add_text(w, hx + random.uniform(-20, 20), hy - 45, COLOR_YELLOW if idx < 3 else COLOR_RED, 32 if idx < 3 else 42, 0.6)

        tl.at(t0, do_stomp)
        tl.tween(t0 + 0.04, 0.18, lambda t: (setattr(h, "scale_x", lerp(1.15, 1.0, t)), setattr(h, "scale_y", lerp(0.85, 1.0, t)), setattr(h, "y", d.get_head_top_pos()[1] + 30 - math.sin(t * math.pi) * 46)), ease=linear)

    tl.at(1.76, lambda: (ctx.set_pose("hero_jump"), setattr(h, "flip_x", True), a.play("whoosh", 0.8)))

    def jump_home(t: float):
        hx, hy = d.get_head_top_pos()
        h.x = lerp(hx, HERO_HOME_X, t)
        h.y = lerp(hy + 20, HERO_HOME_Y, t) - math.sin(t * math.pi) * 165.0

    tl.tween(1.76, 0.44, jump_home, ease=ease_out_quad)
    tl.at(2.20, lambda: (setattr(h, "flip_x", False), ctx.set_pose("hero_thumbsup")))
    return tl


# 7. 屎雷: Uses dedicated hero_cover_ears pose while waiting for BOOM!
def _skill_7_bomb(ctx: SkillContext) -> Timeline:
    h, d, p, a, fx = ctx.hero, ctx.doll, ctx.projectiles, ctx.audio, ctx.fx
    tl = Timeline(2.65, on_finish=lambda: _finish_hero(ctx))

    tl.at(0.0, lambda: (ctx.set_pose("hero_sneak"), fx.add_text("嘿嘿嘿...", h.x + 20, h.y - 220, COLOR_WHITE, 26, 0.6)))
    tl.tween(0.0, 0.48, lambda t: setattr(h, "x", lerp(HERO_HOME_X, 415, t)), ease=ease_in_out_quad)

    def throw_bomb():
        ctx.set_pose("hero_aim")
        sx, sy = h.get_hand_launch_pos()
        tx, ty = d.get_hit_center()
        vx, vy = ctx.aim_velocity(sx, sy, tx, ty, 0.30, 520.0)
        a.play("whoosh", 0.85)
        p.spawn(Projectile("poop_bomb", sx, sy, vx, vy, gravity=520.0, spin_speed=520.0, kind="bomb", fuse_time=1.55))

    tl.at(0.50, throw_bomb)
    tl.at(0.68, lambda: (ctx.set_pose("hero_run"), setattr(h, "flip_x", True), a.play("whoosh", 0.7)))
    tl.tween(0.68, 0.36, lambda t: setattr(h, "x", lerp(415, HERO_HOME_X - 25, t)), ease=ease_out_quad)
    tl.at(1.04, lambda: (setattr(h, "flip_x", False), ctx.set_pose("hero_cover_ears", "hero_squat")))
    tl.at(2.38, lambda: (ctx.set_pose("hero_cheer"), setattr(h, "x", HERO_HOME_X)))
    return tl


# 8. 大便枪: Rapid 12-round barrage with oversized poop blaster
def _skill_8_gatling(ctx: SkillContext) -> Timeline:
    h, d, p, a, fx = ctx.hero, ctx.doll, ctx.projectiles, ctx.audio, ctx.fx
    tl = Timeline(2.15, on_finish=lambda: _finish_hero(ctx))

    tl.at(0.0, lambda: (ctx.set_pose("hero_aim"), setattr(h, "show_gun", True), a.play("click", 0.9), d.set_scared(1.8), fx.add_text("哒哒哒哒！", h.x + 80, h.y - 210, COLOR_YELLOW, 34, 0.8)))

    for i in range(12):
        fire_t = 0.22 + i * 0.11

        def fire_bullet(idx=i):
            h.trigger_gun_recoil()
            sx, sy = h.get_gun_muzzle_pos()
            tx, ty = d.get_hit_center()
            ty += random.uniform(-42, 42)
            vx, vy = ctx.aim_velocity(sx, sy, tx, ty, 0.24, 180.0)
            a.play("gun_shot", 0.82)
            fx.shake(3.0, 0.08)
            p.spawn(Projectile("poop_normal", sx, sy, vx, vy, gravity=180.0, spin_speed=900.0, scale=0.68, impulse=2.4, hit_word=random.choice(["突！", "啪！", "连击！"])))

        tl.at(fire_t, fire_bullet)

    tl.at(1.68, lambda: (setattr(h, "show_gun", False), ctx.set_pose("hero_thumbsup")))
    return tl


# 9. 弹力屎: Super elastic rubber poop bouncing 7 times around screen & doll!
def _skill_9_bouncy(ctx: SkillContext) -> Timeline:
    h, d, p, a, fx = ctx.hero, ctx.doll, ctx.projectiles, ctx.audio, ctx.fx
    tl = Timeline(2.25, on_finish=lambda: _finish_hero(ctx))

    tl.at(0.0, lambda: (ctx.set_pose("hero_aim"), d.set_scared(1.4)))

    def fire_bouncy():
        sx, sy = h.get_hand_launch_pos()
        a.play("boing", 0.95)
        fx.add_text("弹力屎！！", sx + 40, sy - 60, COLOR_YELLOW, 34, 0.7)
        p.spawn(Projectile("poop_normal", sx, sy, 390.0, 260.0, gravity=920.0, spin_speed=780.0, scale=1.08, impulse=5.8, kind="bouncy", max_bounces=7, hit_word="弹弹弹！"))

    tl.at(0.24, fire_bouncy)
    tl.at(0.75, lambda: ctx.set_pose("hero_idle"))
    tl.at(1.85, lambda: ctx.set_pose("hero_thumbsup"))
    return tl


# 10. 连环屎: 14 staggered high-angle mortar barrage blanketing the doll!
def _skill_10_barrage(ctx: SkillContext) -> Timeline:
    h, d, p, a, fx = ctx.hero, ctx.doll, ctx.projectiles, ctx.audio, ctx.fx
    tl = Timeline(2.45, on_finish=lambda: _finish_hero(ctx))

    tl.at(0.0, lambda: (ctx.set_pose("hero_moon"), setattr(h, "wobble_amp", 3.5), d.set_scared(2.0), fx.add_text("连环大轰炸！！", h.x + 60, h.y - 210, COLOR_ORANGE, 36, 0.85)))

    for i in range(14):
        ft = 0.16 + i * 0.11

        def fire_mortar(idx=i):
            sx, sy = h.get_rear_launch_pos()
            tx, ty = d.get_hit_center()
            tx += random.uniform(-35, 35)
            ty += random.uniform(-35, 35)
            flight_t = random.uniform(0.42, 0.62)
            vx, vy = ctx.aim_velocity(sx, sy, tx, ty, flight_t, 1080.0)
            if idx % 2 == 0:
                a.play("fart_pop", 0.72)
            fx.spawn_fart_cloud(sx, sy, vx_bias=80, count=3)
            p.spawn(Projectile("poop_normal", sx, sy, vx, vy, gravity=1080.0, spin_speed=random.uniform(450, 880), scale=random.uniform(0.75, 1.05), impulse=3.4, hit_word=random.choice(["啪！", "咚！", "轰！"])))

        tl.at(ft, fire_mortar)

    tl.at(1.82, lambda: (setattr(h, "wobble_amp", 0.0), ctx.set_pose("hero_cheer")))
    return tl


# 11. 综合连击（终极必杀）
def _skill_11_ultimate(ctx: SkillContext) -> Timeline:
    h, d, p, a, fx = ctx.hero, ctx.doll, ctx.projectiles, ctx.audio, ctx.fx
    tl = Timeline(4.65, on_finish=lambda: _finish_hero(ctx))

    tl.at(0.0, lambda: (ctx.set_pose("hero_cheer"), a.play("fanfare", 0.95), fx.show_cutin("终极必杀：综合连击！！", 0.95), d.set_scared(4.0)))
    tl.at(0.95, lambda: (ctx.set_pose("hero_rocket", "hero_jump"), a.play("fart_rocket", 0.95)))

    def dash_in(t: float):
        tx, ty = d.get_hit_center()
        h.x = lerp(HERO_HOME_X, tx - 35, t)
        h.y = lerp(HERO_HOME_Y - 25, ty + 65, t)
        if random.random() < 0.75:
            fx.spawn_fart_cloud(h.x - 70, h.y - 75, vx_bias=-240, count=2)

    tl.tween(0.95, 0.34, dash_in, ease=ease_in_quad)

    def p1_hit():
        tx, ty = d.get_hit_center()
        a.play("hit_slap", 1.0)
        d.on_hit(impulse=10.5, heavy=True, add_splats=2)
        fx.hit_stop(0.05)
        fx.shake(12.0, 0.25)
        fx.spawn_stars(tx, ty, count=12)
        fx.add_text("第一击！", tx, ty - 75, COLOR_YELLOW, 36, 0.6)

    tl.at(1.29, p1_hit)
    tl.tween(1.30, 0.36, lambda t: (ctx.set_pose("hero_flip", "hero_jump"), setattr(h, "x", lerp(560, HERO_HOME_X, t)), setattr(h, "y", HERO_HOME_Y - math.sin(t * math.pi) * 145), setattr(h, "angle", t * 360.0)), ease=ease_out_quad)

    tl.at(1.68, lambda: (setattr(h, "angle", 0.0), setattr(h, "y", HERO_HOME_Y), ctx.set_pose("hero_aim"), setattr(h, "show_gun", True)))
    for i in range(8):
        ft = 1.72 + i * 0.09

        def rapid(idx=i):
            h.trigger_gun_recoil()
            sx, sy = h.get_gun_muzzle_pos()
            tx, ty = d.get_hit_center()
            vx, vy = ctx.aim_velocity(sx, sy, tx, ty + random.uniform(-35, 35), 0.22, 160.0)
            a.play("gun_shot", 0.8)
            p.spawn(Projectile("poop_normal", sx, sy, vx, vy, gravity=160.0, spin_speed=880.0, scale=0.72, impulse=2.5, hit_word="连射！"))

        tl.at(ft, rapid)

    def plant_bomb():
        h.show_gun = False
        ctx.set_pose("hero_aim")
        sx, sy = h.get_hand_launch_pos()
        tx, ty = d.get_hit_center()
        vx, vy = ctx.aim_velocity(sx, sy, tx, ty, 0.26, 460.0)
        a.play("whoosh", 0.9)
        p.spawn(Projectile("poop_bomb", sx, sy, vx, vy, gravity=460.0, spin_speed=560.0, kind="bomb", fuse_time=1.15))

    tl.at(2.52, plant_bomb)
    tl.at(2.80, lambda: (ctx.set_pose("hero_strain", "hero_squat"), setattr(h, "wobble_amp", 6.5), fx.spawn_stars(h.x, h.y - 100, count=12)))
    tl.at(3.22, lambda: ctx.set_pose("hero_moon"))

    def fire_finale():
        h.wobble_amp = 0.0
        sx, sy = h.get_rear_launch_pos()
        tx, ty = d.get_hit_center()
        vx, vy = ctx.aim_velocity(sx, sy, tx, ty, 0.42, 460.0)
        a.play("fart_rocket", 1.0)
        fx.spawn_fart_cloud(sx, sy, vx_bias=240, count=18)
        p.spawn(Projectile("poop_giant", sx, sy, vx, vy, gravity=460.0, spin_speed=240.0, scale=1.15, impulse=14.0, heavy=True, kind="giant", hit_word="终极奥义！！"))

    tl.at(3.40, fire_finale)
    tl.at(3.98, lambda: (ctx.set_pose("hero_cheer"), a.play("fanfare", 0.75), d.set_temporary_state("doll_upside_down", 2.2, recovery="doll_ko"), fx.add_text("大获全胜！！", h.x + 20, h.y - 235, COLOR_YELLOW, 38, 0.8)))
    return tl


# ============================================================================
# PAGE 2: 7 ORIGINAL EXPANSION SKILLS (12 ~ 18) WITH INTERACTIVE STAGE PROPS
# ============================================================================

# 12. 倒立旋转屎: Balances upside-down in hero_handstand, wobbling & spraying an 8-shot fountain!
def _skill_12_handstand(ctx: SkillContext) -> Timeline:
    h, d, p, a, fx = ctx.hero, ctx.doll, ctx.projectiles, ctx.audio, ctx.fx
    tl = Timeline(2.25, on_finish=lambda: _finish_hero(ctx))

    tl.at(0.0, lambda: (ctx.set_pose("hero_run"), a.play("whoosh", 0.7), d.set_scared(1.8)))
    tl.tween(0.0, 0.28, lambda t: setattr(h, "x", lerp(HERO_HOME_X, 340, t)), ease=ease_out_quad)
    tl.at(0.28, lambda: (ctx.set_pose("hero_handstand", "hero_jump"), a.play("boing", 0.85), fx.add_text("倒立喷射！！", 340, HERO_HOME_Y - 235, COLOR_YELLOW, 34, 0.85)))

    # Energetic spinning handstand wobble (alternating horizontal flip + rock!)
    def handstand_wobble(t: float):
        h.angle = math.sin(t * math.pi * 8.0) * 14.0
        h.scale_x = 0.85 + 0.25 * abs(math.cos(t * math.pi * 8.0))
        h.flip_x = (int(t * 10) % 2 == 1)

    tl.tween(0.30, 1.35, handstand_wobble, ease=linear)

    for i in range(8):
        ft = 0.36 + i * 0.15

        def spray(idx=i):
            sx, sy = h.x, h.y - 140
            tx, ty = d.get_hit_center()
            vx, vy = ctx.aim_velocity(sx, sy, tx + random.uniform(-25, 25), ty + random.uniform(-35, 25), 0.38, 920.0)
            a.play("fart_pop", 0.78)
            fx.spawn_fart_cloud(sx, sy - 15, vx_bias=50, count=4)
            p.spawn(Projectile("poop_normal", sx, sy, vx, vy, gravity=920.0, spin_speed=760.0, scale=0.92, impulse=4.2, hit_word=random.choice(["倒立命中！", "糊脸！", "花式！"])))

        tl.at(ft, spray)

    tl.at(1.70, lambda: (setattr(h, "angle", 0.0), setattr(h, "scale_x", 1.0), setattr(h, "flip_x", False), ctx.set_pose("hero_jump"), a.play("whoosh", 0.75)))
    tl.tween(1.70, 0.38, lambda t: (setattr(h, "x", lerp(340, HERO_HOME_X, t)), setattr(h, "y", HERO_HOME_Y - math.sin(t * math.pi) * 120)), ease=ease_out_quad)
    tl.at(2.08, lambda: ctx.set_pose("hero_thumbsup"))
    return tl


# 13. 低空滑铲屎: Baseball low ground slide underneath the doll firing 3 upward trick shots!
def _skill_13_low_slide(ctx: SkillContext) -> Timeline:
    h, d, p, a, fx = ctx.hero, ctx.doll, ctx.projectiles, ctx.audio, ctx.fx
    tl = Timeline(1.95, on_finish=lambda: _finish_hero(ctx))

    tl.at(0.0, lambda: (ctx.set_pose("hero_run"), a.play("whoosh", 0.8), d.set_scared(1.3)))
    tl.tween(0.0, 0.25, lambda t: setattr(h, "x", lerp(HERO_HOME_X, 310, t)), ease=linear)
    tl.at(0.25, lambda: (ctx.set_pose("hero_slide", "hero_lying"), a.play("whoosh", 0.95), fx.add_text("低空滑铲！！", 380, HERO_HOME_Y - 190, COLOR_ORANGE, 34, 0.75)))

    def slide_motion(t: float):
        h.x = lerp(310, 560, t)
        if random.random() < 0.7:
            fx.spawn_fart_cloud(h.x - 85, HERO_HOME_Y - 22, vx_bias=-160, count=1)

    tl.tween(0.25, 0.65, slide_motion, ease=ease_out_quad)

    for i, ft in enumerate((0.38, 0.54, 0.70)):
        def low_shot(idx=i):
            sx, sy = h.x + 50, HERO_HOME_Y - 52
            tx, ty = d.get_hit_center()
            vx, vy = ctx.aim_velocity(sx, sy, tx, ty, 0.24, 340.0)
            a.play("fart_pop", 0.9)
            fx.shake(4.5, 0.12)
            p.spawn(Projectile("poop_normal", sx, sy, vx, vy, gravity=340.0, spin_speed=840.0, scale=1.05, impulse=6.4, hit_word="偷袭下盘！" if idx < 2 else "铲飞！！"))

        tl.at(ft, low_shot)

    tl.at(1.02, lambda: (ctx.set_pose("hero_jump"), setattr(h, "flip_x", True), a.play("whoosh", 0.8)))
    tl.tween(1.02, 0.52, lambda t: (setattr(h, "x", lerp(560, HERO_HOME_X, t)), setattr(h, "y", HERO_HOME_Y - math.sin(t * math.pi) * 160)), ease=ease_out_quad)
    tl.at(1.56, lambda: (setattr(h, "flip_x", False), ctx.set_pose("hero_thumbsup")))
    return tl


# 14. 直升机旋风: Hovers spinning as hero_helicopter and sweeps a roaring prop_tornado across the doll!
def _skill_14_helicopter(ctx: SkillContext) -> Timeline:
    h, d, sp, a, fx = ctx.hero, ctx.doll, ctx.stage_props, ctx.audio, ctx.fx
    tl = Timeline(2.85, on_finish=lambda: _finish_hero(ctx))
    tornado_holder: list[StageProp] = []

    tl.at(0.0, lambda: (ctx.set_pose("hero_helicopter", "hero_jump"), a.play("whoosh", 0.95), d.set_scared(2.4), fx.add_text("直升机旋风！！", 300, 165, COLOR_YELLOW, 38, 0.95)))

    # Liftoff & furious helicopter rotor spin illusion (scale_x oscillates smoothly like 3D horizontal spin!)
    def heli_hover(t: float):
        h.x = lerp(HERO_HOME_X, 340, min(1.0, t * 2.5))
        h.y = lerp(HERO_HOME_Y, 270, min(1.0, t * 3.0)) + math.sin(t * math.pi * 6) * 14
        cyc = math.cos(t * math.pi * 16.0)
        h.flip_x = cyc < 0
        h.scale_x = max(0.28, abs(cyc))

    tl.tween(0.0, 2.05, heli_hover, ease=linear)

    def spawn_tornado():
        a.play("fart_rocket", 1.0)
        tp = sp.add(StageProp("prop_tornado", 360, HERO_HOME_Y + 8, scale_x=0.35, scale_y=0.35, anchor="midbottom", layer="front", wobble=4.0))
        tornado_holder.append(tp)

    tl.at(0.45, spawn_tornado)

    def move_tornado(t: float):
        if not tornado_holder:
            return
        tp = tornado_holder[0]
        tx, _ = d.get_hit_center()
        tp.x = lerp(360, tx + 30, ease_in_out_quad(min(1.0, t * 1.15)))
        sc = lerp(0.45, 1.32, min(1.0, t * 2.0))
        tp.scale_x = sc * (0.88 + 0.16 * math.sin(t * 40.0))
        tp.scale_y = sc
        if t > 0.82:
            tp.alpha = int(255 * (1.0 - (t - 0.82) / 0.18))

    tl.tween(0.45, 1.75, move_tornado, ease=linear)

    # 5 escalating whirlwind hits as the brown tornado engulfs the doll!
    for i in range(5):
        ht = 0.95 + i * 0.22

        def tornado_hit(idx=i):
            tx, ty = d.get_hit_center()
            a.play("whoosh", 0.85)
            a.play("splat", 0.82)
            d.on_hit(impulse=(7.2 if idx % 2 == 0 else -6.8), heavy=(idx == 4), add_splats=1, force_recovery="doll_upside_down" if idx == 4 else "doll_dizzy")
            fx.shake(6.5 if idx < 4 else 12.0, 0.18)
            fx.spawn_splat_particles(tx, ty, count=12, speed=310)
            fx.add_text("呼呼呼！" if idx < 4 else "转晕了！！", tx + random.uniform(-30, 30), ty - 65, COLOR_YELLOW if idx < 4 else COLOR_RED, 32 if idx < 4 else 42, 0.65)

        tl.at(ht, tornado_hit)

    tl.at(2.15, lambda: (setattr(h, "flip_x", False), setattr(h, "scale_x", 1.0), ctx.set_pose("hero_jump")))
    tl.tween(2.15, 0.45, lambda t: (setattr(h, "x", lerp(340, HERO_HOME_X, t)), setattr(h, "y", lerp(270, HERO_HOME_Y, t))), ease=ease_out_bounce)
    tl.at(2.60, lambda: ctx.set_pose("hero_cheer"))
    return tl


# 15. 便便加农炮: Rolls out vintage iron prop_cannon, covers ears (hero_cover_ears), fires huge cannonball!
def _skill_15_cannon(ctx: SkillContext) -> Timeline:
    h, d, p, sp, a, fx = ctx.hero, ctx.doll, ctx.projectiles, ctx.stage_props, ctx.audio, ctx.fx
    tl = Timeline(2.85, on_finish=lambda: _finish_hero(ctx))
    cannon_holder: list[StageProp] = []

    def drop_cannon():
        a.play("hit_slap", 0.9)
        fx.shake(7.0, 0.18)
        cp = sp.add(StageProp("prop_cannon", 335, HERO_HOME_Y + 4, scale_x=1.05, scale_y=1.05, anchor="midbottom", layer="front"))
        cannon_holder.append(cp)
        d.set_scared(2.4)
        fx.add_text("架起大炮！！", 335, HERO_HOME_Y - 175, COLOR_YELLOW, 34, 0.75)

    tl.at(0.05, drop_cannon)
    # Doodieman dashes back & covers his ears anticipating the blast!
    tl.at(0.18, lambda: (ctx.set_pose("hero_run"), setattr(h, "flip_x", True)))
    tl.tween(0.18, 0.32, lambda t: setattr(h, "x", lerp(HERO_HOME_X, 130, t)), ease=ease_out_quad)
    tl.at(0.52, lambda: (setattr(h, "flip_x", False), ctx.set_pose("hero_cover_ears", "hero_squat")))

    # Countdown ticks + cannon vibrating before firing
    for idx, num in enumerate(("3", "2", "1")):
        tt = 0.65 + idx * 0.34
        tl.at(tt, lambda n=num: (a.play("fuse_tick", 0.9), fx.add_text(n, 280, HERO_HOME_Y - 145, COLOR_YELLOW if n != "1" else COLOR_RED, 40, 0.32), setattr(cannon_holder[0], "wobble", 3.5) if cannon_holder else None))

    def fire_cannon():
        if cannon_holder:
            cannon_holder[0].wobble = 0.0
        a.play("boom", 1.0)
        fx.shake(15.0, 0.32)
        sx, sy = 415, HERO_HOME_Y - 102
        tx, ty = d.get_hit_center()
        vx, vy = ctx.aim_velocity(sx, sy, tx, ty, 0.28, 320.0)
        fx.add_explosion(ctx.assets.get("explosion_boom"), sx + 12, sy, scale=0.85)
        fx.add_text("开炮！！", sx + 10, sy - 75, COLOR_RED, 46, 0.85)
        p.spawn(Projectile("poop_giant", sx, sy, vx, vy, gravity=320.0, spin_speed=420.0, scale=0.88, impulse=13.5, heavy=True, kind="giant", hit_word="炮轰成渣！！"))

    tl.at(1.70, fire_cannon)
    # Cannon recoil kickback
    tl.tween(1.70, 0.22, lambda t: setattr(cannon_holder[0], "x", lerp(335, 275, t)) if cannon_holder else None, ease=ease_out_quad)
    tl.at(2.22, lambda: ctx.set_pose("hero_cheer"))
    tl.tween(2.25, 0.45, lambda t: setattr(h, "x", lerp(130, HERO_HOME_X, t)), ease=ease_out_quad)
    return tl


# 16. 蹦床杂技屎: Places prop_trampoline, bounces 3 progressively higher flips raining poop onto the doll!
def _skill_16_trampoline(ctx: SkillContext) -> Timeline:
    h, d, p, sp, a, fx = ctx.hero, ctx.doll, ctx.projectiles, ctx.stage_props, ctx.audio, ctx.fx
    tl = Timeline(2.95, on_finish=lambda: _finish_hero(ctx))
    tramp_holder: list[StageProp] = []

    def place_tramp():
        a.play("boing", 0.75)
        tp = sp.add(StageProp("prop_trampoline", 330, HERO_HOME_Y + 4, anchor="midbottom", layer="back"))
        tramp_holder.append(tp)
        d.set_scared(2.5)
        fx.add_text("蹦床杂技！！", 330, HERO_HOME_Y - 170, COLOR_YELLOW, 34, 0.75)

    tl.at(0.0, place_tramp)
    tl.at(0.05, lambda: ctx.set_pose("hero_jump"))
    tl.tween(0.05, 0.28, lambda t: (setattr(h, "x", lerp(HERO_HOME_X, 330, t)), setattr(h, "y", lerp(HERO_HOME_Y, HERO_HOME_Y - 42, t) - math.sin(t * math.pi) * 90)), ease=linear)

    # 3 escalating trampoline jumps!
    jumps = [(0.34, 0.62, 195.0, "一跳！"), (0.98, 0.68, 255.0, "二跳！"), (1.68, 0.72, 305.0, "飞天终结！！")]
    for idx, (st, dur, height, label) in enumerate(jumps):
        def bounce_takeoff(i=idx, lbl=label):
            a.play("boing", 0.95)
            ctx.set_pose("hero_flip" if i >= 1 else "hero_jump", "hero_jump")
            if tramp_holder:
                tramp_holder[0].scale_x, tramp_holder[0].scale_y = 1.18, 0.78
            fx.add_text(lbl, 330, HERO_HOME_Y - 125, COLOR_YELLOW, 30, 0.55)

        tl.at(st, bounce_takeoff)
        tl.tween(st + 0.04, 0.18, lambda t: (setattr(tramp_holder[0], "scale_x", lerp(1.18, 1.0, t)), setattr(tramp_holder[0], "scale_y", lerp(0.78, 1.0, t))) if tramp_holder else None, ease=ease_out_back)

        def jump_motion(t: float, h_max=height, flips=(1 if idx < 2 else 2)):
            h.y = (HERO_HOME_Y - 42) - math.sin(t * math.pi) * h_max
            h.angle = t * 360.0 * flips

        tl.tween(st, dur, jump_motion, ease=linear)

        def apex_drop(i=idx):
            sx, sy = h.x + 15, h.y - 80
            tx, ty = d.get_hit_center()
            vx, vy = ctx.aim_velocity(sx, sy, tx, ty, 0.34, 840.0)
            a.play("fart_pop", 0.9)
            fx.spawn_fart_cloud(sx, sy, vx_bias=-80, count=7)
            if i == 2:
                p.spawn(Projectile("poop_giant", sx, sy, vx, vy, gravity=840.0, spin_speed=360.0, scale=0.78, impulse=11.0, heavy=True, kind="giant", hit_word="天降正义！！"))
            else:
                p.spawn(Projectile("poop_normal", sx, sy, vx, vy, gravity=840.0, spin_speed=720.0, scale=1.05, impulse=5.8, hit_word="空中糊脸！"))

        tl.at(st + dur * 0.48, apex_drop)

    tl.at(2.42, lambda: (setattr(h, "angle", 0.0), ctx.set_pose("hero_jump"), setattr(h, "flip_x", True)))
    tl.tween(2.42, 0.36, lambda t: (setattr(h, "x", lerp(330, HERO_HOME_X, t)), setattr(h, "y", lerp(HERO_HOME_Y - 42, HERO_HOME_Y, t) - math.sin(t * math.pi) * 110)), ease=ease_out_quad)
    tl.at(2.78, lambda: (setattr(h, "flip_x", False), ctx.set_pose("hero_cheer")))
    return tl


# 17. 超级毒气屁: Swells up as hero_puffed, blasts toxic-green skull prop_fart_cloud knocking doll out cold!
def _skill_17_toxic_fart(ctx: SkillContext) -> Timeline:
    h, d, sp, a, fx = ctx.hero, ctx.doll, ctx.stage_props, ctx.audio, ctx.fx
    tl = Timeline(2.85, on_finish=lambda: _finish_hero(ctx))
    cloud_holder: list[StageProp] = []

    tl.at(0.0, lambda: (ctx.set_pose("hero_puffed", "hero_strain"), a.play("belly_rumble", 0.95), d.set_scared(2.4), fx.add_text("深吸一口气...", h.x, h.y - 230, COLOR_GREEN, 32, 0.75)))
    # Swell up like a balloon!
    tl.tween(0.0, 0.72, lambda t: (setattr(h, "scale_x", lerp(1.0, 1.32, t)), setattr(h, "scale_y", lerp(1.0, 1.24, t)), setattr(h, "wobble_amp", lerp(1.0, 6.5, t))), ease=ease_out_quad)

    def release_gas():
        h.wobble_amp = 0.0
        h.scale_x, h.scale_y = 0.88, 1.08
        ctx.set_pose("hero_moon")
        a.play("fart_rocket", 1.0)
        fx.shake(10.0, 0.3)
        sx, sy = h.get_rear_launch_pos()
        fx.add_text("生化毒气屁！！", sx + 120, sy - 95, (142, 238, 86), 44, 0.95)
        cp = sp.add(StageProp("prop_fart_cloud", sx + 40, sy - 10, scale_x=0.35, scale_y=0.35, anchor="center", layer="front", wobble=3.0))
        cloud_holder.append(cp)

    tl.at(0.75, release_gas)
    tl.tween(0.78, 0.25, lambda t: (setattr(h, "scale_x", lerp(0.88, 1.0, t)), setattr(h, "scale_y", lerp(1.08, 1.0, t))), ease=ease_out_back)

    def drift_cloud(t: float):
        if not cloud_holder:
            return
        cp = cloud_holder[0]
        tx, ty = d.get_hit_center()
        cp.x = lerp(310, tx, ease_out_quad(min(1.0, t * 1.45)))
        cp.y = lerp(410, ty - 15, ease_out_quad(min(1.0, t * 1.45))) + math.sin(t * 14.0) * 10
        sc = lerp(0.40, 1.55, ease_out_quad(min(1.0, t * 1.25)))
        cp.scale_x = sc
        cp.scale_y = sc
        if t > 0.72:
            cp.alpha = int(255 * (1.0 - (t - 0.72) / 0.28))

    tl.tween(0.75, 1.85, drift_cloud, ease=linear)

    # 3 choking gas hits on the doll culminating in instant KO!
    for idx, (ht, word) in enumerate([(1.25, "好臭！！"), (1.62, "咳咳咳！"), (2.00, "彻底熏晕！！")]):
        def gas_tick(i=idx, w=word):
            tx, ty = d.get_hit_center()
            a.play("fart_pop", 0.75)
            d.on_hit(impulse=4.5 if i < 2 else 9.0, heavy=(i == 2), add_splats=0, force_recovery="doll_ko" if i == 2 else "doll_dizzy")
            fx.spawn_fart_cloud(tx, ty, vx_bias=0, count=12)
            fx.add_text(w, tx + random.uniform(-25, 25), ty - 70, (148, 245, 92) if i < 2 else COLOR_RED, 34 if i < 2 else 44, 0.7)

        tl.at(ht, gas_tick)

    tl.at(2.30, lambda: ctx.set_pose("hero_thumbsup"))
    return tl


# 18. 夺命马桶搋: Summons cartoon prop_toilet, sits smugly (hero_sit), fires 3 plungers + toilet slam!
def _skill_18_toilet_plunger(ctx: SkillContext) -> Timeline:
    h, d, p, sp, a, fx = ctx.hero, ctx.doll, ctx.projectiles, ctx.stage_props, ctx.audio, ctx.fx
    tl = Timeline(2.95, on_finish=lambda: _finish_hero(ctx))
    toilet_holder: list[StageProp] = []

    def spawn_toilet():
        a.play("hit_slap", 0.85)
        fx.shake(6.0, 0.16)
        tp = sp.add(StageProp("prop_toilet", HERO_HOME_X + 6, HERO_HOME_Y + 4, anchor="midbottom", layer="back"))
        toilet_holder.append(tp)
        ctx.set_pose("hero_sit", "hero_squat")
        h.y = HERO_HOME_Y - 56
        d.set_scared(2.4)
        fx.add_text("马桶王座！！", HERO_HOME_X + 20, HERO_HOME_Y - 265, COLOR_YELLOW, 36, 0.85)

    tl.at(0.05, spawn_toilet)

    # Fire 3 flying red rubber plungers straight at the doll!
    for i in range(3):
        ft = 0.48 + i * 0.34

        def fire_plunger(idx=i):
            sx, sy = HERO_HOME_X + 70, HERO_HOME_Y - 145
            tx, ty = d.get_hit_center()
            vx, vy = ctx.aim_velocity(sx, sy, tx, ty + random.uniform(-28, 28), 0.26, 220.0)
            a.play("boing", 0.9)
            fx.shake(4.0, 0.1)
            p.spawn(Projectile("prop_plunger", sx, sy, vx, vy, gravity=220.0, spin_speed=0.0, scale=0.95, impulse=6.8, hit_word="啵唧吸住！" if idx < 2 else "夺命搋子！！"))

        tl.at(ft, fire_plunger)

    # Finale: Doodieman jumps off and launches the entire toilet at the doll!
    def launch_toilet():
        h.y = HERO_HOME_Y
        ctx.set_pose("hero_aim")
        if toilet_holder:
            sp.remove(toilet_holder[0])
        sx, sy = HERO_HOME_X + 60, HERO_HOME_Y - 110
        tx, ty = d.get_hit_center()
        vx, vy = ctx.aim_velocity(sx, sy, tx, ty, 0.42, 620.0)
        a.play("whoosh", 1.0)
        fx.add_text("终极冲水！！", sx + 80, sy - 85, COLOR_RED, 44, 0.85)
        p.spawn(Projectile("prop_toilet", sx, sy, vx, vy, gravity=620.0, spin_speed=320.0, scale=0.92, impulse=13.5, heavy=True, kind="giant", hit_word="冲进下水道！！"))

    tl.at(1.65, launch_toilet)
    tl.at(2.32, lambda: (ctx.set_pose("hero_cheer"), a.play("fanfare", 0.72)))
    return tl


SKILLS_CATALOG: list[SkillInfo] = [
    # Page 0: Classic 1-11
    SkillInfo(1,  "空翻屎",     "1 空翻",  "1", 0, _skill_1_backflip),
    SkillInfo(2,  "躺屎",       "2 躺屎",  "2", 0, _skill_2_lying),
    SkillInfo(3,  "命中屎",     "3 命中",  "3", 0, _skill_3_direct),
    SkillInfo(4,  "巨屎",       "4 巨屎",  "4", 0, _skill_4_giant),
    SkillInfo(5,  "屁冲天撞",   "5 冲撞",  "5", 0, _skill_5_rocket_charge),
    SkillInfo(6,  "上头干屎",   "6 上头",  "6", 0, _skill_6_head_stomp),
    SkillInfo(7,  "屎雷",       "7 屎雷",  "7", 0, _skill_7_bomb),
    SkillInfo(8,  "大便枪",     "8 机枪",  "8", 0, _skill_8_gatling),
    SkillInfo(9,  "弹力屎",     "9 弹力",  "9", 0, _skill_9_bouncy),
    SkillInfo(10, "连环屎",     "10 连环", "0", 0, _skill_10_barrage),
    SkillInfo(11, "综合连击",   "11 必杀", "-", 0, _skill_11_ultimate),
    # Page 1: Original Expansion 12-18
    SkillInfo(12, "倒立旋转屎", "12 倒立", "1", 1, _skill_12_handstand),
    SkillInfo(13, "低空滑铲屎", "13 滑铲", "2", 1, _skill_13_low_slide),
    SkillInfo(14, "直升机旋风", "14 旋风", "3", 1, _skill_14_helicopter),
    SkillInfo(15, "便便加农炮", "15 大炮", "4", 1, _skill_15_cannon),
    SkillInfo(16, "蹦床杂技屎", "16 蹦床", "5", 1, _skill_16_trampoline),
    SkillInfo(17, "超级毒气屁", "17 毒气", "6", 1, _skill_17_toxic_fart),
    SkillInfo(18, "夺命马桶搋", "18 马桶", "7", 1, _skill_18_toilet_plunger),
]

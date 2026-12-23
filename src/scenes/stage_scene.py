"""
Classic 4399 Main Stage Scene (18 Skills across 2 clean pages):
- Page 0: Classic 1-11 skills (1-9, 0, -)
- Page 1: Original Expansion 12-18 skills (1-7)
- Switch pages smoothly via bottom tab pills or Tab key!
"""
import pygame
from src.assets_loader import AssetManager
from src.audio import AudioManager
from src.config import (
    COLOR_BAR_BG,
    COLOR_BLUE,
    COLOR_GREEN,
    COLOR_INK,
    COLOR_ORANGE,
    COLOR_RED,
    COLOR_WHITE,
    COLOR_YELLOW,
    SCREEN_H,
    SCREEN_W,
    draw_outlined_text,
    get_font,
)
from src.engine.particles import EffectsManager
from src.engine.tween import Timeline
from src.entities.doll import VoodooDoll
from src.entities.hero import HeroEntity
from src.entities.projectile import ProjectileManager
from src.entities.stage_prop import StagePropManager
from src.skills.catalog import SKILLS_CATALOG, SkillContext, SkillInfo


KEY_TO_SLOT = {
    pygame.K_1: 0,
    pygame.K_2: 1,
    pygame.K_3: 2,
    pygame.K_4: 3,
    pygame.K_5: 4,
    pygame.K_6: 5,
    pygame.K_7: 6,
    pygame.K_8: 7,
    pygame.K_9: 8,
    pygame.K_0: 9,
    pygame.K_MINUS: 10,
    pygame.K_KP1: 0,
    pygame.K_KP2: 1,
    pygame.K_KP3: 2,
    pygame.K_KP4: 3,
    pygame.K_KP5: 4,
    pygame.K_KP6: 5,
    pygame.K_KP7: 6,
    pygame.K_KP8: 7,
    pygame.K_KP9: 8,
    pygame.K_KP0: 9,
}


class StageScene:
    def __init__(self, assets: AssetManager, audio: AudioManager, doll_name: str = "倒霉蛋"):
        self.assets = assets
        self.audio = audio
        self.fx = EffectsManager()
        self.hero = HeroEntity(assets)
        self.stage_props = StagePropManager(assets)

        # Available stage backgrounds with exact wooden beam anchor points
        self.bg_options: list[tuple[str, str, float, float]] = []
        if assets.has("bg_stage"):
            self.bg_options.append(("bg_stage", "经典木屋", 702.0, 114.0))
        if assets.has("bg_backyard"):
            self.bg_options.append(("bg_backyard", "阳光后院", 560.0, 108.0))
        self.bg_idx = 0

        _, _, ax, ay = self.bg_options[self.bg_idx]
        self.doll = VoodooDoll(assets, name=doll_name, anchor_x=ax, anchor_y=ay)
        self.projectiles = ProjectileManager(assets, audio, self.fx)

        self.active_timeline: Timeline | None = None
        self.active_skill_id: int | None = None
        self.request_rename = False

        # 2-Page skill bar (Page 0 = Classic 1-11, Page 1 = Expansion 12-18)
        self.current_page = 0
        self.page_rects: dict[int, list[tuple[SkillInfo, pygame.Rect]]] = {
            0: self._build_page_rects(0),
            1: self._build_page_rects(1),
        }
        self.hover_skill_id: int | None = None

        # Crisp page tab buttons cleanly resting right on top-left of skill tray
        self.tab_page0 = pygame.Rect(14, 514, 134, 34)
        self.tab_page1 = pygame.Rect(156, 514, 168, 34)

        # Top-right utility buttons
        self.btn_bg = pygame.Rect(506, 12, 102, 36)
        self.btn_rename = pygame.Rect(618, 12, 102, 36)
        self.btn_clean = pygame.Rect(730, 12, 102, 36)
        self.btn_mute = pygame.Rect(842, 12, 104, 36)
        self.mouse_pos = (0, 0)

    def _build_page_rects(self, page: int) -> list[tuple[SkillInfo, pygame.Rect]]:
        items = [s for s in SKILLS_CATALOG if s.page == page]
        count = len(items)
        bar_y = 562
        btn_h = 64
        gap = 8 if count <= 8 else 7
        margin_x = 14
        total_w = SCREEN_W - margin_x * 2
        btn_w = (total_w - gap * (count - 1)) // count
        rects = []
        for i, skill in enumerate(items):
            bx = margin_x + i * (btn_w + gap)
            rects.append((skill, pygame.Rect(bx, bar_y, btn_w, btn_h)))
        return rects

    def switch_page(self, page: int):
        page = page % 2
        if page != self.current_page:
            self.current_page = page
            self.hover_skill_id = None
            self.audio.play("click", 0.65)

    def toggle_background(self):
        if len(self.bg_options) <= 1:
            return
        self.bg_idx = (self.bg_idx + 1) % len(self.bg_options)
        _, _, ax, ay = self.bg_options[self.bg_idx]
        self.doll.set_anchor(ax, ay)
        self.audio.play("click", 0.7)

    def trigger_skill(self, skill_id: int) -> bool:
        if self.active_timeline is not None and not self.active_timeline.finished:
            return False
        skill = next((s for s in SKILLS_CATALOG if s.skill_id == skill_id), None)
        if skill is None:
            return False
        self.audio.play("click", 0.6)
        self.hero.reset_home()
        self.stage_props.clear()
        self.hero.busy = True
        self.active_skill_id = skill_id
        ctx = SkillContext(self.hero, self.doll, self.projectiles, self.stage_props, self.assets, self.audio, self.fx)
        self.active_timeline = skill.builder(ctx)
        return True

    def clean_stage(self):
        self.audio.play("clean", 0.85)
        self.doll.clean()
        self.fx.clear_bg_splats()
        dx, dy = self.doll.get_hit_center()
        self.fx.spawn_clean_sparkles(dx, dy, count=26)
        self.fx.add_text("焕然一新！", dx, dy - 75, (120, 230, 255), 32, 0.85)

    def handle_event(self, event: pygame.event.Event):
        if event.type == pygame.MOUSEMOTION:
            self.mouse_pos = event.pos
            self.hover_skill_id = None
            for skill, rect in self.page_rects[self.current_page]:
                if rect.collidepoint(event.pos):
                    self.hover_skill_id = skill.skill_id
                    break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if self.tab_page0.collidepoint(pos):
                self.switch_page(0)
                return
            if self.tab_page1.collidepoint(pos):
                self.switch_page(1)
                return
            if len(self.bg_options) > 1 and self.btn_bg.collidepoint(pos):
                self.toggle_background()
                return
            if self.btn_rename.collidepoint(pos):
                self.audio.play("click", 0.7)
                self.request_rename = True
                return
            if self.btn_clean.collidepoint(pos):
                self.clean_stage()
                return
            if self.btn_mute.collidepoint(pos):
                self.audio.toggle_mute()
                self.audio.play("click", 0.7)
                return
            for skill, rect in self.page_rects[self.current_page]:
                if rect.collidepoint(pos):
                    self.trigger_skill(skill.skill_id)
                    return
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_TAB:
                self.switch_page(1 - self.current_page)
            elif event.key in KEY_TO_SLOT:
                slot = KEY_TO_SLOT[event.key]
                page_items = self.page_rects[self.current_page]
                if 0 <= slot < len(page_items):
                    self.trigger_skill(page_items[slot][0].skill_id)
            elif event.key == pygame.K_b:
                self.toggle_background()
            elif event.key == pygame.K_c:
                self.clean_stage()
            elif event.key == pygame.K_m:
                self.audio.toggle_mute()
            elif event.key == pygame.K_ESCAPE:
                self.request_rename = True

    def update(self, dt: float):
        paused_by_hitstop = self.fx.update(dt)
        if paused_by_hitstop:
            return

        if self.active_timeline is not None:
            self.active_timeline.update(dt)
            if self.active_timeline.finished:
                self.active_timeline = None
                self.active_skill_id = None
                self.hero.busy = False

        self.hero.update(dt)
        self.doll.update(dt)
        self.projectiles.update(dt, self.doll)
        self.stage_props.update(dt)

    def _draw_top_ui(self, surface: pygame.Surface):
        badge = pygame.Rect(14, 12, 274, 36)
        pygame.draw.rect(surface, (28, 22, 20), badge, border_radius=10)
        pygame.draw.rect(surface, COLOR_YELLOW, badge, width=2, border_radius=10)
        info_txt = f"目标：{self.doll.name}   命中：{self.doll.hit_count}"
        surf = get_font(17, bold=True).render(info_txt, True, COLOR_WHITE)
        surface.blit(surf, surf.get_rect(midleft=(badge.left + 12, badge.centery)))

        buttons = []
        if len(self.bg_options) > 1:
            buttons.append((self.btn_bg, "切换场景", (134, 92, 206)))
        buttons.extend([
            (self.btn_rename, "更换名字", COLOR_BLUE),
            (self.btn_clean, "清洗布偶", COLOR_GREEN),
            (self.btn_mute, "音效：关" if self.audio.muted else "音效：开", (120, 110, 105) if self.audio.muted else COLOR_ORANGE),
        ])
        f_btn = get_font(16, bold=True)
        for rect, label, col in buttons:
            hov = rect.collidepoint(self.mouse_pos)
            r = rect.inflate(4, 3) if hov else rect
            pygame.draw.rect(surface, COLOR_INK, r.move(2, 2), border_radius=10)
            pygame.draw.rect(surface, col, r, border_radius=10)
            pygame.draw.rect(surface, COLOR_INK, r, width=2, border_radius=10)
            draw_outlined_text(surface, label, f_btn, COLOR_WHITE, r.center, COLOR_INK, 2)

    def _draw_skill_bar(self, surface: pygame.Surface):
        # Page switcher tabs right above the tray
        f_tab = get_font(15, bold=True)
        for p_idx, rect, label in (
            (0, self.tab_page0, "经典 1~11 招"),
            (1, self.tab_page1, "进阶 12~18 招 (Tab)"),
        ):
            active = self.current_page == p_idx
            fill = COLOR_YELLOW if active else (76, 64, 58)
            txt_c = COLOR_INK if active else COLOR_WHITE
            pygame.draw.rect(surface, fill, rect, border_top_left_radius=10, border_top_right_radius=10)
            pygame.draw.rect(surface, COLOR_INK, rect, width=3, border_top_left_radius=10, border_top_right_radius=10)
            t_surf = f_tab.render(label, True, txt_c)
            surface.blit(t_surf, t_surf.get_rect(center=rect.center))

        # Bottom comic control tray
        tray = pygame.Rect(0, 548, SCREEN_W, SCREEN_H - 548)
        pygame.draw.rect(surface, COLOR_BAR_BG, tray)
        pygame.draw.line(surface, COLOR_YELLOW, (0, tray.top), (SCREEN_W, tray.top), 4)
        pygame.draw.line(surface, COLOR_INK, (0, tray.top + 4), (SCREEN_W, tray.top + 4), 2)

        f_num = get_font(22, bold=True)
        f_lbl = get_font(14 if self.current_page == 0 else 16, bold=True)

        busy = self.active_timeline is not None
        for skill, base_rect in self.page_rects[self.current_page]:
            is_active = self.active_skill_id == skill.skill_id
            is_hover = self.hover_skill_id == skill.skill_id
            is_special = skill.skill_id in (11, 18)

            rect = base_rect.move(0, -6) if (is_hover and not busy) or is_active else base_rect

            if is_active:
                fill = (255, 240, 96) if not is_special else (255, 92, 60)
            elif is_special:
                fill = (232, 46, 38) if not is_hover else (255, 72, 52)
            elif self.current_page == 1:
                fill = (102, 206, 118) if (is_hover and not busy) else ((76, 178, 92) if not busy else (96, 126, 102))
            elif is_hover and not busy:
                fill = (255, 224, 82)
            else:
                fill = (238, 178, 52) if not busy else (156, 134, 96)

            pygame.draw.rect(surface, COLOR_INK, rect.move(2, 3), border_radius=10)
            pygame.draw.rect(surface, fill, rect, border_radius=10)
            border_c = COLOR_WHITE if is_active else COLOR_INK
            pygame.draw.rect(surface, border_c, rect, width=3, border_radius=10)

            num_col = COLOR_YELLOW if is_special else COLOR_WHITE
            draw_outlined_text(surface, str(skill.skill_id), f_num, num_col, (rect.centerx, rect.top + 22), COLOR_INK, 2)

            short_txt = skill.short_label.split(" ", 1)[1]
            lbl_col = COLOR_INK if (is_active and not is_special) else (COLOR_WHITE if (is_special or self.current_page == 1) else COLOR_INK)
            lbl_surf = f_lbl.render(short_txt, True, lbl_col)
            surface.blit(lbl_surf, lbl_surf.get_rect(center=(rect.centerx, rect.bottom - 15)))

        # Hover / Active skill callout positioned cleanly on right side above the tray
        show_id = self.active_skill_id if self.active_skill_id else self.hover_skill_id
        if show_id is not None:
            sk = next((s for s in SKILLS_CATALOG if s.skill_id == show_id), None)
            if sk:
                pill_txt = f"【第 {sk.skill_id} 招】{sk.name}  （快捷键：{sk.key_hint}）"
                draw_outlined_text(surface, pill_txt, get_font(19, bold=True), COLOR_YELLOW, (640, 530), COLOR_INK, 3)

    def draw(self, surface: pygame.Surface):
        ox, oy = self.fx.shake_ox, self.fx.shake_oy

        # 1. Stage background + persistent splats
        bg_key = self.bg_options[self.bg_idx][0]
        surface.fill(COLOR_INK)
        surface.blit(self.assets.get(bg_key), (ox, oy))
        self.fx.draw_bg_splats(surface, ox, oy)

        # 2. Back-layer props (trampoline, toilet seat behind hero)
        self.stage_props.draw(surface, "back", ox, oy)

        # 3. Hanging Voodoo Doll + Hero + Front-layer props (cannon, tornado, gas cloud) + Projectiles
        self.doll.draw(surface, ox, oy)
        self.hero.draw(surface, ox, oy)
        self.stage_props.draw(surface, "front", ox, oy)
        self.projectiles.draw(surface, ox, oy)

        # 4. Foreground comic VFX
        self.fx.draw_foreground(surface, ox, oy)

        # 5. Crisp unshaken UI
        self._draw_top_ui(surface)
        self._draw_skill_bar(surface)

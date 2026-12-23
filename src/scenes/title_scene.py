"""
Classic 4399 Title & Doll Naming Scene with full Windows Chinese IME support.
"""
import math
import pygame
from src.assets_loader import AssetManager
from src.audio import AudioManager
from src.config import (
    COLOR_BROWN,
    COLOR_CREAM,
    COLOR_INK,
    COLOR_ORANGE,
    COLOR_RED,
    COLOR_RED_DARK,
    COLOR_WHITE,
    COLOR_YELLOW,
    SCREEN_H,
    SCREEN_W,
    draw_outlined_text,
    get_font,
)


class TitleScene:
    def __init__(self, assets: AssetManager, audio: AudioManager, initial_name: str = ""):
        self.assets = assets
        self.audio = audio
        self.name_text = initial_name[:8]
        self.composition_text = ""  # Live Windows IME pre-edit string
        self.time = 0.0
        self.submitted_name: str | None = None

        self.input_rect = pygame.Rect(SCREEN_W // 2 - 175, 338, 350, 56)
        self.start_btn = pygame.Rect(SCREEN_W // 2 - 125, 424, 250, 64)
        self.hover_start = False

        try:
            pygame.key.start_text_input()
            pygame.key.set_text_input_rect(self.input_rect)
        except Exception:
            pass

    def _confirm(self):
        self.audio.play("fanfare", 0.85)
        try:
            pygame.key.stop_text_input()
        except Exception:
            pass
        final_name = self.name_text.strip() or "倒霉蛋"
        self.submitted_name = final_name[:8]

    def handle_event(self, event: pygame.event.Event):
        if event.type == pygame.MOUSEMOTION:
            self.hover_start = self.start_btn.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.start_btn.collidepoint(event.pos):
                self._confirm()
            elif self.input_rect.collidepoint(event.pos):
                try:
                    pygame.key.start_text_input()
                    pygame.key.set_text_input_rect(self.input_rect)
                except Exception:
                    pass
        elif event.type == pygame.TEXTEDITING:
            self.composition_text = event.text
        elif event.type == pygame.TEXTINPUT:
            self.composition_text = ""
            if len(self.name_text) < 8:
                self.name_text = (self.name_text + event.text)[:8]
                self.audio.play("click", 0.45)
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER:
                if not self.composition_text:
                    self._confirm()
            elif event.key == pygame.K_BACKSPACE:
                if not self.composition_text and self.name_text:
                    self.name_text = self.name_text[:-1]
                    self.audio.play("click", 0.35)

    def update(self, dt: float):
        self.time += dt

    def draw(self, surface: pygame.Surface):
        # Stage background with subtle warm comic overlay
        surface.blit(self.assets.get("bg_stage"), (0, 0))
        veil = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        veil.fill((25, 20, 18, 95))
        surface.blit(veil, (0, 0))

        # Left Doodieman mascot pose with playful bounce
        hero_spr = self.assets.get("hero_thumbsup")
        bob = int(math.sin(self.time * 4.0) * 6)
        surface.blit(hero_spr, hero_spr.get_rect(midbottom=(155, 555 + bob)))

        # Right scared Voodoo Doll gently swaying
        doll_spr = self.assets.get("doll_scared")
        sway = math.sin(self.time * 3.2) * 8.0
        rot_doll = pygame.transform.rotozoom(doll_spr, sway, 0.92)
        surface.blit(rot_doll, rot_doll.get_rect(center=(812, 345)))

        # Central retro 4399 comic card panel
        card = pygame.Rect(SCREEN_W // 2 - 255, 195, 510, 326)
        pygame.draw.rect(surface, COLOR_INK, card.move(6, 6), border_radius=22)
        pygame.draw.rect(surface, COLOR_CREAM, card, border_radius=22)
        pygame.draw.rect(surface, COLOR_INK, card, width=4, border_radius=22)

        # Giant iconic comic Title
        title_bob = int(math.sin(self.time * 3.0) * 4)
        draw_outlined_text(surface, "大 便 超 人", get_font(76, bold=True), COLOR_YELLOW, (SCREEN_W // 2, 102 + title_bob), COLOR_RED_DARK, 6)
        draw_outlined_text(surface, "4399 经典 1:1 复刻版", get_font(22, bold=True), COLOR_WHITE, (SCREEN_W // 2, 162), COLOR_INK, 3)

        # Naming prompt
        draw_outlined_text(surface, "请输入小布偶的名字（你最想恶搞的人）：", get_font(22, bold=True), COLOR_BROWN, (SCREEN_W // 2, 265), COLOR_WHITE, 1)
        sub_hint = get_font(15, bold=False).render("支持中文输入法，最多 8 个字；留空默认「倒霉蛋」", True, (115, 98, 86))
        surface.blit(sub_hint, sub_hint.get_rect(center=(SCREEN_W // 2, 305)))

        # Text input box
        pygame.draw.rect(surface, COLOR_WHITE, self.input_rect, border_radius=12)
        pygame.draw.rect(surface, COLOR_RED if int(self.time * 2) % 2 == 0 else COLOR_INK, self.input_rect, width=3, border_radius=12)

        display_str = self.name_text + self.composition_text
        font_in = get_font(28, bold=True)
        if display_str:
            txt_surf = font_in.render(display_str, True, COLOR_INK)
            trect = txt_surf.get_rect(center=self.input_rect.center)
            surface.blit(txt_surf, trect)
            # Underline active IME composition if present
            if self.composition_text:
                comp_w = font_in.size(self.composition_text)[0]
                pygame.draw.line(surface, COLOR_RED, (trect.right - comp_w, trect.bottom - 2), (trect.right, trect.bottom - 2), 3)
            cursor_x = trect.right + 4
        else:
            ph = font_in.render("例如：倒霉蛋 / 老板", True, (175, 168, 160))
            surface.blit(ph, ph.get_rect(center=self.input_rect.center))
            cursor_x = self.input_rect.centerx

        # Blinking caret
        if int(self.time * 2.4) % 2 == 0:
            pygame.draw.line(surface, COLOR_INK, (cursor_x, self.input_rect.top + 12), (cursor_x, self.input_rect.bottom - 12), 3)

        # Start Button
        btn_rect = self.start_btn.inflate(8, 6) if self.hover_start else self.start_btn
        btn_col = (242, 60, 48) if self.hover_start else COLOR_RED
        pygame.draw.rect(surface, COLOR_INK, btn_rect.move(4, 4), border_radius=16)
        pygame.draw.rect(surface, btn_col, btn_rect, border_radius=16)
        pygame.draw.rect(surface, COLOR_INK, btn_rect, width=4, border_radius=16)
        draw_outlined_text(surface, "开始恶搞！", get_font(30, bold=True), COLOR_YELLOW, btn_rect.center, COLOR_INK, 3)

        # Footer controls tip
        tip = get_font(15, bold=False).render("进入后点击底部 1~11 号技能按钮，或按键盘数字键 1-9 / 0 / - 释放招式", True, COLOR_WHITE)
        draw_outlined_text(surface, "进入后点击底部 1~11 号技能按钮，或按键盘 1-9 / 0 / - 释放全部 11 个经典招式", get_font(16, bold=True), COLOR_WHITE, (SCREEN_W // 2, 588), COLOR_INK, 2)

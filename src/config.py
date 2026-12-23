"""
Global configuration, classic 4399 color palette, stage coordinates,
and Windows Chinese font loader for 《大便超人》.
"""
import os
import sys
import pygame

if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    PROJECT_ROOT = sys._MEIPASS
else:
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(PROJECT_ROOT, "assets")
SPRITES_DIR = os.path.join(ASSETS_DIR, "sprites")
SFX_DIR = os.path.join(ASSETS_DIR, "sfx")

SCREEN_W = 960
SCREEN_H = 640
FPS = 60
WINDOW_TITLE = "大便超人 - 4399 经典 1:1 复刻版"

# Stage geometry aligned to the rustic wooden room bg_stage.png (960x640)
GROUND_Y = 532          # Wooden plank floor line where Hero stands
HERO_HOME_X = 210       # Classic left-side superhero standing position
HERO_HOME_Y = GROUND_Y

# Right-side wooden gallows beam underside anchor in bg_stage.png
BEAM_ANCHOR_X = 700     # Center of overhanging wooden beam (clear of right post)
BEAM_ANCHOR_Y = 118     # Exact underside of wooden beam in bg_stage.png
DOLL_ROPE_LEN = 20      # Extra connecting rope from beam down to sprite rope top

# Classic 4399 UI Colors
COLOR_INK = (24, 20, 20)
COLOR_WHITE = (255, 255, 255)
COLOR_CREAM = (255, 250, 236)
COLOR_RED = (224, 34, 38)
COLOR_RED_DARK = (168, 20, 24)
COLOR_YELLOW = (255, 214, 48)
COLOR_ORANGE = (248, 138, 28)
COLOR_BROWN = (122, 74, 32)
COLOR_BROWN_DARK = (82, 46, 18)
COLOR_GREEN = (68, 178, 76)
COLOR_BLUE = (52, 132, 224)
COLOR_BAR_BG = (38, 30, 28)

_FONT_CACHE = {}


def get_font(size: int, bold: bool = True) -> pygame.font.Font:
    key = (size, bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]

    candidates = (
        [
            r"C:\Windows\Fonts\msyhbd.ttc",
            r"C:\Windows\Fonts\simhei.ttf",
            r"C:\Windows\Fonts\msyh.ttc",
            r"C:\Windows\Fonts\simsun.ttc",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\msyh.ttc",
            r"C:\Windows\Fonts\simhei.ttf",
            r"C:\Windows\Fonts\msyhbd.ttc",
        ]
    )
    font = None
    for path in candidates:
        if os.path.exists(path):
            try:
                font = pygame.font.Font(path, size)
                break
            except Exception:
                continue
    if font is None:
        font = pygame.font.SysFont("microsoftyahei,simhei,arial", size, bold=bold)

    _FONT_CACHE[key] = font
    return font


def draw_outlined_text(
    surface: pygame.Surface,
    text: str,
    font: pygame.font.Font,
    color,
    pos,
    outline_color=COLOR_INK,
    outline_width: int = 2,
    center: bool = True,
):
    """Render bold classic 4399 comic text with crisp dark outline."""
    base = font.render(text, True, color)
    out = font.render(text, True, outline_color)
    rect = base.get_rect(center=pos) if center else base.get_rect(topleft=pos)
    for dx in range(-outline_width, outline_width + 1):
        for dy in range(-outline_width, outline_width + 1):
            if dx * dx + dy * dy <= outline_width * outline_width + 1 and (dx != 0 or dy != 0):
                surface.blit(out, (rect.x + dx, rect.y + dy))
    surface.blit(base, rect)
    return rect

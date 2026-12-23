"""
Entry point for 《大便超人》 - 4399 经典 1:1 复刻版 (Python + Pygame-ce).
Run with: python main.py
"""
import sys
import pygame

from src.assets_loader import AssetManager
from src.audio import AudioManager
from src.config import FPS, SCREEN_H, SCREEN_W, WINDOW_TITLE
from src.scenes.stage_scene import StageScene
from src.scenes.title_scene import TitleScene


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption(WINDOW_TITLE)
    clock = pygame.time.Clock()

    assets = AssetManager()
    audio = AudioManager()

    # Set game window icon to Doodieman thumbs-up pose!
    try:
        pygame.display.set_icon(assets.get("hero_thumbsup"))
    except Exception:
        pass

    current_name = ""
    scene = TitleScene(assets, audio, initial_name=current_name)

    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break
            scene.handle_event(event)

        if not running:
            break

        scene.update(dt)

        # Scene transitions
        if isinstance(scene, TitleScene) and scene.submitted_name is not None:
            current_name = scene.submitted_name
            scene = StageScene(assets, audio, doll_name=current_name)
        elif isinstance(scene, StageScene) and scene.request_rename:
            current_name = scene.doll.name
            scene = TitleScene(assets, audio, initial_name=current_name)

        scene.draw(screen)
        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()

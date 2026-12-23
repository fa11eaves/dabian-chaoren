"""
Automated headless verification suite for 《大便超人》 4399 经典 1:1 复刻版 (All 18 Skills!).
"""
import os
import sys
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import pygame
from src.assets_loader import AssetManager
from src.audio import AudioManager
from src.config import SCREEN_H, SCREEN_W, SFX_DIR, SPRITES_DIR
from src.engine.physics import PendulumPhysics
from src.scenes.stage_scene import StageScene
from src.scenes.title_scene import TitleScene
from src.skills.catalog import SKILLS_CATALOG


class TestDoodiemanRemake(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        cls.assets = AssetManager()
        cls.audio = AudioManager()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_assets_and_sfx_complete(self):
        pngs = {f for f in os.listdir(SPRITES_DIR) if f.endswith(".png")}
        wavs = {f for f in os.listdir(SFX_DIR) if f.endswith(".wav")}
        required_pngs = {
            "bg_stage.png",
            "hero_thumbsup.png", "hero_idle.png", "hero_run.png", "hero_moon.png",
            "hero_aim.png", "hero_jump.png", "hero_cheer.png", "hero_squat.png", "hero_sneak.png",
            "hero_handstand.png", "hero_slide.png", "hero_helicopter.png",
            "hero_sit.png", "hero_cover_ears.png", "hero_puffed.png",
            "doll_idle.png", "doll_scared.png", "doll_hit_right.png", "doll_dizzy.png",
            "doll_hit_hard.png", "doll_messy.png", "doll_angry.png", "doll_ko.png", "doll_upside_down.png",
            "poop_normal.png", "poop_giant.png", "poop_bomb.png", "splat_decal.png",
            "poop_gun.png", "explosion_boom.png",
            "prop_cannon.png", "prop_trampoline.png", "prop_fart_cloud.png",
            "prop_tornado.png", "prop_toilet.png", "prop_plunger.png",
        }
        missing = required_pngs - pngs
        self.assertFalse(missing, f"Missing required PNG sprites: {missing}")
        self.assertGreaterEqual(len(wavs), 12)

    def test_pendulum_physics_impulse_and_damping(self):
        p = PendulumPhysics()
        p.apply_impulse(8.0)
        for _ in range(15):
            p.update(1 / 60)
        self.assertGreater(abs(p.theta), 0.15)
        for _ in range(600):
            p.update(1 / 60)
        self.assertLess(abs(p.theta), 0.05)

    def test_title_scene_renders_and_submits_chinese_name(self):
        title = TitleScene(self.assets, self.audio)
        title.handle_event(pygame.event.Event(pygame.TEXTINPUT, {"text": "老板"}))
        title.update(0.1)
        title.draw(self.screen)
        title.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RETURN}))
        self.assertEqual(title.submitted_name, "老板")

    def test_all_18_skills_end_to_end(self):
        self.assertEqual(len(SKILLS_CATALOG), 18)
        stage = StageScene(self.assets, self.audio, doll_name="测试靶子")
        dt = 1.0 / 60.0

        for skill in SKILLS_CATALOG:
            with self.subTest(skill=f"{skill.skill_id}:{skill.name}"):
                stage.switch_page(skill.page)
                hits_before = stage.doll.hit_count
                started = stage.trigger_skill(skill.skill_id)
                self.assertTrue(started, f"Skill {skill.skill_id} failed to start")

                for frame in range(int(6.5 * 60)):
                    stage.update(dt)
                    if frame % 15 == 0:
                        stage.draw(self.screen)

                self.assertIsNone(stage.active_timeline, f"Skill {skill.skill_id} did not finish cleanly")
                self.assertFalse(stage.hero.busy)
                self.assertEqual(stage.hero.pose, "hero_idle")
                self.assertEqual(len(stage.stage_props.props), 0, f"Stage props leaked after skill {skill.skill_id}")
                self.assertGreater(stage.doll.hit_count, hits_before, f"Skill {skill.skill_id} dealt 0 hits")

        stage.clean_stage()
        self.assertEqual(stage.doll.hit_count, 0)
        self.assertEqual(stage.doll.state, "doll_idle")


if __name__ == "__main__":
    unittest.main()

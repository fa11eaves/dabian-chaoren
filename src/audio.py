"""
Retro cartoon sound effects manager with automatic multi-variant randomization
(e.g. play('fart_pop') rotates randomly among fart_pop, fart_pop_1..4 so rapid shots
sound organically chaotic and hilarious just like original 4399 Flash!).
"""
import os
import random
import re
import pygame
from src.config import SFX_DIR


class AudioManager:
    def __init__(self):
        self.muted = False
        self.enabled = False
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.groups: dict[str, list[pygame.mixer.Sound]] = {}
        self._last_choice: dict[str, int] = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)
            pygame.mixer.set_num_channels(16)
            self.enabled = True
            self._load_all()
        except Exception:
            self.enabled = False

    def _load_all(self):
        if not os.path.isdir(SFX_DIR):
            return
        for fname in sorted(os.listdir(SFX_DIR)):
            if not fname.lower().endswith(".wav"):
                continue
            key = os.path.splitext(fname)[0]
            try:
                snd = pygame.mixer.Sound(os.path.join(SFX_DIR, fname))
                self.sounds[key] = snd
                base = re.sub(r"_\d+$", "", key)
                self.groups.setdefault(base, []).append(snd)
            except Exception:
                continue

    def play(self, key: str, volume: float = 0.85):
        if not self.enabled or self.muted:
            return
        pool = self.groups.get(key)
        if pool:
            if len(pool) > 1:
                last = self._last_choice.get(key, -1)
                choices = [i for i in range(len(pool)) if i != last]
                idx = random.choice(choices)
                self._last_choice[key] = idx
                snd = pool[idx]
            else:
                snd = pool[0]
        else:
            snd = self.sounds.get(key)
        if snd is not None:
            try:
                snd.set_volume(max(0.0, min(1.0, volume)))
                snd.play()
            except Exception:
                pass

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        return self.muted

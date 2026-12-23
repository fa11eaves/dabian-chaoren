"""
Cartoon easing functions and non-blocking Timeline choreographer for 11 skills.
"""
import math
from typing import Callable


def linear(t: float) -> float:
    return t


def ease_in_quad(t: float) -> float:
    return t * t


def ease_out_quad(t: float) -> float:
    return 1.0 - (1.0 - t) * (1.0 - t)


def ease_in_out_quad(t: float) -> float:
    return 2 * t * t if t < 0.5 else 1.0 - ((-2 * t + 2) ** 2) / 2.0


def ease_out_cubic(t: float) -> float:
    return 1.0 - (1.0 - t) ** 3


def ease_out_back(t: float) -> float:
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def ease_out_bounce(t: float) -> float:
    n1, d1 = 7.5625, 2.75
    if t < 1 / d1:
        return n1 * t * t
    if t < 2 / d1:
        t -= 1.5 / d1
        return n1 * t * t + 0.75
    if t < 2.5 / d1:
        t -= 2.25 / d1
        return n1 * t * t + 0.9375
    t -= 2.625 / d1
    return n1 * t * t + 0.984375


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


class _EventItem:
    __slots__ = ("t", "fn", "fired")

    def __init__(self, t: float, fn: Callable[[], None]):
        self.t = t
        self.fn = fn
        self.fired = False


class _TweenItem:
    __slots__ = ("start", "duration", "fn", "ease", "done")

    def __init__(self, start: float, duration: float, fn: Callable[[float], None], ease: Callable[[float], float]):
        self.start = start
        self.duration = max(1e-4, duration)
        self.fn = fn
        self.ease = ease
        self.done = False


class Timeline:
    """Declarative sequence scheduler that runs smoothly at any frame rate."""

    def __init__(self, total_duration: float, on_finish: Callable[[], None] | None = None):
        self.total_duration = total_duration
        self.on_finish = on_finish
        self.elapsed = 0.0
        self.finished = False
        self._events: list[_EventItem] = []
        self._tweens: list[_TweenItem] = []

    def at(self, t: float, fn: Callable[[], None]) -> "Timeline":
        self._events.append(_EventItem(t, fn))
        return self

    def tween(
        self,
        start: float,
        duration: float,
        fn: Callable[[float], None],
        ease: Callable[[float], float] = ease_out_quad,
    ) -> "Timeline":
        self._tweens.append(_TweenItem(start, duration, fn, ease))
        return self

    def update(self, dt: float):
        if self.finished:
            return
        self.elapsed += dt

        # Fire scheduled events in chronological order
        self._events.sort(key=lambda e: e.t)
        for ev in self._events:
            if not ev.fired and self.elapsed >= ev.t:
                ev.fired = True
                ev.fn()

        # Update active tweens
        for tw in self._tweens:
            if tw.done or self.elapsed < tw.start:
                continue
            raw = (self.elapsed - tw.start) / tw.duration
            if raw >= 1.0:
                tw.fn(tw.ease(1.0))
                tw.done = True
            else:
                tw.fn(tw.ease(raw))

        if self.elapsed >= self.total_duration:
            # Ensure any remaining events/tweens complete cleanly
            for ev in self._events:
                if not ev.fired:
                    ev.fired = True
                    ev.fn()
            for tw in self._tweens:
                if not tw.done:
                    tw.fn(tw.ease(1.0))
                    tw.done = True
            self.finished = True
            if self.on_finish:
                self.on_finish()

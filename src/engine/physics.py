"""
Damped pendulum physics for the hanging Voodoo Doll.
"""
import math


class PendulumPhysics:
    """
    Simulates a hanging ragdoll swinging from an overhead wooden beam:
        alpha = -(g / L) * sin(theta) - damping * omega
    theta = 0 is straight down; positive theta swings to the RIGHT (away from Doodieman).
    """

    def __init__(self, gravity_over_len: float = 28.0, damping: float = 2.6, max_angle_deg: float = 72.0):
        self.gravity_over_len = gravity_over_len
        self.damping = damping
        self.max_angle = math.radians(max_angle_deg)
        self.theta = 0.0
        self.omega = 0.0

    def apply_impulse(self, impulse_rad_per_sec: float):
        self.omega += impulse_rad_per_sec
        self.omega = max(-14.0, min(14.0, self.omega))

    def update(self, dt: float):
        # Sub-step for rock-solid numerical stability even on frame hitches
        steps = 2
        h = min(dt, 0.05) / steps
        for _ in range(steps):
            alpha = -self.gravity_over_len * math.sin(self.theta) - self.damping * self.omega
            self.omega += alpha * h
            self.theta += self.omega * h
            if self.theta > self.max_angle:
                self.theta = self.max_angle
                self.omega *= -0.45
            elif self.theta < -self.max_angle:
                self.theta = -self.max_angle
                self.omega *= -0.45

        # Gentle rest snap when nearly stationary
        if abs(self.theta) < 0.002 and abs(self.omega) < 0.005:
            self.theta = 0.0
            self.omega = 0.0

    @property
    def angle_deg(self) -> float:
        return math.degrees(self.theta)

    def reset(self):
        self.theta = 0.0
        self.omega = 0.0

"""Small, optional input-humanization layer.

The goal is not to defeat anti-cheat; it is to avoid perfectly uniform click
offsets and perfectly fixed action spacing. Keep every distribution bounded so
the caller still lands inside the intended UI element and game timers are not
put at risk.

Distributions used here:

- click offset: truncated radial Gaussian around the target center
- action delay: log-normal (right-skewed like human pauses), clipped
- hover/click/key/scroll timings: clipped log-normal around a median
- occasional longer pause: small probability, bounded

Profiles are intentionally conservative. ``subtle`` is the default; ``normal``
and ``cautious`` add more variance and a little more latency.
"""

from __future__ import annotations

import math
import random
import threading

from module.config import cfg

PROFILES: dict[str, dict] = {
    "subtle": {
        "offset_sigma": 0.22,
        "interval_sigma": 0.08,
        "interval_min": 0.90,
        "interval_max": 1.10,
        "action": (0.10, 0.20, 0.05, 0.25),
        "long_pause_prob": 0.01,
        "long_pause_min": 0.25,
        "long_pause_max": 0.60,
        "hover": (0.11, 0.020, 0.08, 0.16),
        "click_hold": (0.035, 0.008, 0.020, 0.060),
        "click_gap": (0.040, 0.010, 0.020, 0.080),
        "key_hold": (0.040, 0.010, 0.020, 0.070),
        "key_interval": (0.070, 0.020, 0.040, 0.140),
        "drag_hold": (0.28, 0.05, 0.20, 0.42),
        "scroll_interval": (0.045, 0.015, 0.025, 0.100),
        "move_sigma": 0.12,
        "move_min": 0.12,
        "move_max": 0.45,
        "curve": 0.04,
        "drag_lateral": 1.5,
    },
    "normal": {
        "offset_sigma": 0.30,
        "interval_sigma": 0.12,
        "interval_min": 0.85,
        "interval_max": 1.18,
        "action": (0.16, 0.25, 0.08, 0.40),
        "long_pause_prob": 0.03,
        "long_pause_min": 0.30,
        "long_pause_max": 0.90,
        "hover": (0.12, 0.030, 0.08, 0.20),
        "click_hold": (0.040, 0.010, 0.020, 0.075),
        "click_gap": (0.050, 0.015, 0.025, 0.100),
        "key_hold": (0.045, 0.012, 0.020, 0.080),
        "key_interval": (0.080, 0.025, 0.040, 0.180),
        "drag_hold": (0.30, 0.06, 0.20, 0.50),
        "scroll_interval": (0.055, 0.020, 0.025, 0.130),
        "move_sigma": 0.16,
        "move_min": 0.12,
        "move_max": 0.60,
        "curve": 0.07,
        "drag_lateral": 2.0,
    },
    "cautious": {
        "offset_sigma": 0.38,
        "interval_sigma": 0.16,
        "interval_min": 0.80,
        "interval_max": 1.25,
        "action": (0.24, 0.30, 0.10, 0.60),
        "long_pause_prob": 0.06,
        "long_pause_min": 0.40,
        "long_pause_max": 1.20,
        "hover": (0.14, 0.035, 0.09, 0.24),
        "click_hold": (0.045, 0.012, 0.020, 0.085),
        "click_gap": (0.060, 0.018, 0.030, 0.120),
        "key_hold": (0.050, 0.014, 0.025, 0.090),
        "key_interval": (0.090, 0.030, 0.045, 0.200),
        "drag_hold": (0.34, 0.07, 0.22, 0.55),
        "scroll_interval": (0.065, 0.025, 0.030, 0.150),
        "move_sigma": 0.20,
        "move_min": 0.14,
        "move_max": 0.80,
        "curve": 0.10,
        "drag_lateral": 2.5,
    },
}

# Base maximum click offset at 1080p. Callers scale this with the actual
# screenshot height and keep it inside the target's safe area.
CLICK_OFFSET_PX_1080 = 6.0
TARGET_SIZE_PX_1080 = 80.0
DRAG_LATERAL_PX_1080 = 2.0


def enabled() -> bool:
    try:
        return bool(cfg.get_value("humanize_input", False))
    except Exception:
        return False


def profile_name() -> str:
    try:
        name = str(cfg.get_value("humanize_profile", "subtle")).lower()
    except Exception:
        name = "subtle"
    return name if name in PROFILES else "subtle"


def _clip(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


class Humanizer:
    """Randomized timings and offsets with bounded distributions."""

    def __init__(self, profile: str | None = None, rng: random.Random | None = None):
        self._profile_override = profile
        self._rng = rng or random.Random()
        self._lock = threading.Lock()

    @property
    def profile(self) -> dict:
        return PROFILES.get(self._profile_override or profile_name(), PROFILES["subtle"])

    def _gauss(self, mu: float, sigma: float) -> float:
        with self._lock:
            return self._rng.gauss(mu, sigma)

    def _random(self) -> float:
        with self._lock:
            return self._rng.random()

    def _uniform(self, low: float, high: float) -> float:
        with self._lock:
            return self._rng.uniform(low, high)

    def _lognormal(self, median: float, sigma: float, low: float, high: float) -> float:
        value = math.exp(self._gauss(math.log(median), sigma))
        return _clip(value, low, high)

    def click_offset(self, max_px: float) -> tuple[float, float]:
        """Truncated radial Gaussian offset around a target center."""
        if max_px <= 0:
            return 0.0, 0.0
        sigma = max_px * float(self.profile["offset_sigma"])
        dx = self._gauss(0.0, sigma)
        dy = self._gauss(0.0, sigma)
        radius = math.hypot(dx, dy)
        if radius > max_px:
            scale = max_px / radius
            dx *= scale
            dy *= scale
        return dx, dy

    def jitter_interval(self, base: float) -> float:
        """Log-normal jitter around a throttle interval."""
        if base <= 0:
            return base
        p = self.profile
        value = base * math.exp(self._gauss(0.0, float(p["interval_sigma"])))
        return _clip(value, base * p["interval_min"], base * p["interval_max"])

    def action_delay(self, profile: str | None = None) -> float:
        p = PROFILES.get(profile, self.profile) if profile else self.profile
        median, sigma, low, high = p["action"]
        value = self._lognormal(median, sigma, low, high)
        if self._random() < p["long_pause_prob"]:
            value += self._uniform(p["long_pause_min"], p["long_pause_max"])
        return value

    def hover_delay(self) -> float:
        return self._lognormal(*self.profile["hover"])

    def click_hold(self) -> float:
        return self._lognormal(*self.profile["click_hold"])

    def click_gap(self) -> float:
        return self._lognormal(*self.profile["click_gap"])

    def key_hold(self) -> float:
        return self._lognormal(*self.profile["key_hold"])

    def key_interval(self) -> float:
        return self._lognormal(*self.profile["key_interval"])

    def drag_hold(self) -> float:
        return self._lognormal(*self.profile["drag_hold"])

    def scroll_interval(self) -> float:
        return self._lognormal(*self.profile["scroll_interval"])

    def edge_point(self, width: float, height: float) -> tuple[float, float]:
        """Return a random point just inside one of the four window edges."""
        width = max(2.0, float(width))
        height = max(2.0, float(height))
        margin = max(1.0, min(width, height) * 0.02)
        margin = min(margin, (min(width, height) - 1.0) / 2.0)
        side = self._random()
        if side < 0.25:
            return self._uniform(margin, width - margin), margin
        if side < 0.50:
            return self._uniform(margin, width - margin), height - margin
        if side < 0.75:
            return margin, self._uniform(margin, height - margin)
        return width - margin, self._uniform(margin, height - margin)

    def move_duration(self, distance: float, target_size: float) -> float:
        """Fitts's-law movement time with a small right-skewed jitter."""
        if distance <= 1:
            return 0.0
        p = self.profile
        base = 0.12 + 0.11 * math.log2(distance / max(target_size, 1.0) + 1.0)
        value = base * math.exp(self._gauss(0.0, float(p["move_sigma"])))
        return _clip(value, p["move_min"], p["move_max"])

    def move_path(
        self, start: tuple[float, float], end: tuple[float, float], duration: float
    ) -> tuple[list[tuple[float, float]], float]:
        """Bounded Bézier path with independent bends, skewed timing and tremor.

        Two independent lateral control offsets avoid producing scaled copies of
        the same S-curve for repeated moves between the same endpoints. A small
        mean-reverting tremor and randomized step count/easing add path variety
        while keeping every point inside the profile's bounded wobble range.
        """
        sx, sy = float(start[0]), float(start[1])
        ex, ey = float(end[0]), float(end[1])
        dx, dy = ex - sx, ey - sy
        length = math.hypot(dx, dy)
        if duration <= 0 or length < 2:
            return [(ex, ey)], 0.0

        p = self.profile
        base_steps = max(8, min(30, int(duration / 0.025)))
        steps = max(8, min(36, int(round(base_steps * self._uniform(0.8, 1.2)))))
        step_delay = duration / steps
        ux, uy = dx / length, dy / length
        px, py = -uy, ux
        # Each control point gets its own bounded lateral offset.
        bend_bound = length * float(p["curve"]) * 0.4
        bend1 = self._uniform(-bend_bound, bend_bound)
        bend2 = self._uniform(-bend_bound, bend_bound)
        split1 = self._uniform(0.24, 0.44)
        split2 = self._uniform(0.56, 0.78)
        c1x, c1y = sx + dx * split1 + px * bend1, sy + dy * split1 + py * bend1
        c2x, c2y = sx + dx * split2 + px * bend2, sy + dy * split2 + py * bend2
        speed_power = self._uniform(0.8, 1.25)
        tremor_bound = min(2.5, max(0.5, length * float(p["curve"]) * 0.03))
        tremor = 0.0

        points: list[tuple[float, float]] = []
        for index in range(1, steps + 1):
            u = index / steps
            t = (u * u * (3.0 - 2.0 * u)) ** speed_power
            mt = 1.0 - t
            x = mt**3 * sx + 3 * mt * mt * t * c1x + 3 * mt * t * t * c2x + t**3 * ex
            y = mt**3 * sy + 3 * mt * mt * t * c1y + 3 * mt * t * t * c2y + t**3 * ey
            if index < steps:
                tremor = 0.7 * tremor + self._gauss(0.0, tremor_bound * 0.35)
                offset = _clip(tremor, -tremor_bound, tremor_bound) * math.sin(math.pi * u)
                x += px * offset
                y += py * offset
            points.append((x, y))
        points[-1] = (ex, ey)
        return points, step_delay

    def drag_lateral(self, scale: float = 1.0) -> float:
        """Maximum lateral wobble for a drag, in screenshot pixels."""
        return float(self.profile["drag_lateral"]) * scale

    def drag_points(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        steps: int,
        max_lateral: float,
    ) -> list[tuple[float, float]]:
        """Straight drag plus a mean-reverting random-walk lateral jitter.

        The jitter is tapered to zero at both endpoints, so the release point
        is exact.
        """
        sx, sy = float(start[0]), float(start[1])
        ex, ey = float(end[0]), float(end[1])
        dx, dy = ex - sx, ey - sy
        length = math.hypot(dx, dy)
        if steps < 2 or length < 2:
            return [(ex, ey)]

        ux, uy = dx / length, dy / length
        px, py = -uy, ux

        # Mean-reverting random walk: low-frequency hand drift plus a small
        # per-step tremor, tapered to zero at both ends. This looks less
        # synthetic than a single symmetric sine bulge.
        offsets: list[float] = []
        drift = 0.0
        velocity = 0.0
        edge = 0.12
        for index in range(1, steps + 1):
            u = index / steps
            velocity = 0.72 * velocity + self._gauss(0.0, max_lateral * 0.16)
            drift = 0.88 * drift + velocity
            taper = min(1.0, u / edge, (1.0 - u) / edge)
            offset = _clip(drift * taper, -max_lateral, max_lateral) if max_lateral > 0 else 0.0
            offsets.append(offset)
        offsets[-1] = 0.0

        points: list[tuple[float, float]] = []
        for index, offset in enumerate(offsets, start=1):
            u = index / steps
            points.append((sx + dx * u + px * offset, sy + dy * u + py * offset))
        points[-1] = (ex, ey)
        return points

    def step_delay(self, base: float) -> float:
        """Small log-normal jitter around a drag step delay."""
        if base <= 0:
            return base
        return _clip(base * math.exp(self._gauss(0.0, 0.10)), base * 0.85, base * 1.15)


humanizer = Humanizer()


def click_offset(max_px: float) -> tuple[float, float]:
    return humanizer.click_offset(max_px) if enabled() else (0.0, 0.0)


def jitter_interval(base: float) -> float:
    return humanizer.jitter_interval(base) if enabled() else base


def action_delay() -> float:
    return humanizer.action_delay() if enabled() else 0.0


def hover_delay(default: float) -> float:
    return humanizer.hover_delay() if enabled() else default


def click_hold(default: float) -> float:
    return humanizer.click_hold() if enabled() else default


def click_gap(default: float) -> float:
    return humanizer.click_gap() if enabled() else default


def key_hold(default: float) -> float:
    return humanizer.key_hold() if enabled() else default


def key_interval(default: float) -> float:
    return humanizer.key_interval() if enabled() else default


def drag_hold(default: float) -> float:
    return humanizer.drag_hold() if enabled() else default


def scroll_interval(default: float) -> float:
    return humanizer.scroll_interval() if enabled() else default


def edge_point(width: float, height: float) -> tuple[float, float]:
    return humanizer.edge_point(width, height) if enabled() else (0.0, 0.0)


def move_duration(distance: float, target_size: float) -> float:
    return humanizer.move_duration(distance, target_size) if enabled() else 0.0


def move_path(
    start: tuple[float, float], end: tuple[float, float], duration: float
) -> tuple[list[tuple[float, float]], float]:
    return humanizer.move_path(start, end, duration) if enabled() else ([], 0.0)


def drag_lateral(scale: float = 1.0) -> float:
    return humanizer.drag_lateral(scale) if enabled() else 0.0


def drag_points(
    start: tuple[float, float],
    end: tuple[float, float],
    steps: int,
    max_lateral: float,
) -> list[tuple[float, float]]:
    if not enabled():
        return [(float(end[0]), float(end[1]))]
    return humanizer.drag_points(start, end, steps, max_lateral)


def step_delay(base: float) -> float:
    return humanizer.step_delay(base) if enabled() else base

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
    },
}

# Base maximum click offset at 1080p. Callers scale this with the actual
# screenshot height and keep it inside the target's safe area.
CLICK_OFFSET_PX_1080 = 6.0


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

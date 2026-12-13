import math
import random
from unittest.mock import patch

from module.automation import humanize
from module.automation.humanize import Humanizer
from module.config import cfg


def _humanizer(profile: str = "normal") -> Humanizer:
    return Humanizer(profile=profile, rng=random.Random(1234))


def test_click_offsets_are_bounded_and_varied() -> None:
    humanizer = _humanizer()
    offsets = [humanizer.click_offset(10.0) for _ in range(500)]
    assert all(math.hypot(dx, dy) <= 10.0001 for dx, dy in offsets)
    assert len(set(offsets)) > 1
    assert any(dx or dy for dx, dy in offsets)


def test_timing_ranges_follow_the_profile() -> None:
    humanizer = _humanizer()
    for _ in range(200):
        assert 0.5 * 0.85 <= humanizer.jitter_interval(0.5) <= 0.5 * 1.18
        assert 0.08 <= humanizer.hover_delay() <= 0.20
        assert 0.020 <= humanizer.click_hold() <= 0.075
        assert 0.025 <= humanizer.click_gap() <= 0.100
        assert 0.020 <= humanizer.key_hold() <= 0.080
        assert 0.040 <= humanizer.key_interval() <= 0.180
        assert 0.20 <= humanizer.drag_hold() <= 0.50
        assert 0.025 <= humanizer.scroll_interval() <= 0.130


def test_action_delay_is_bounded_even_with_long_pauses() -> None:
    humanizer = _humanizer()
    for _ in range(300):
        delay = humanizer.action_delay()
        assert 0.08 <= delay <= 0.40 + 0.90


def test_disabled_layer_is_a_noop() -> None:
    with patch.object(cfg, "get_value", return_value=False):
        assert humanize.enabled() is False
        assert humanize.click_offset(10.0) == (0.0, 0.0)
        assert humanize.jitter_interval(0.5) == 0.5
        assert humanize.action_delay() == 0.0
        assert humanize.hover_delay(0.12) == 0.12
        assert humanize.click_hold(0.03) == 0.03
        assert humanize.key_interval(0.03) == 0.03

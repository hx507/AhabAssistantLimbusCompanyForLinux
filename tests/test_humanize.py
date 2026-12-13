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


def test_edge_point_is_inside_and_on_an_edge() -> None:
    humanizer = _humanizer()
    width, height = 1920.0, 1080.0
    margin = max(1.0, min(width, height) * 0.02)
    for _ in range(200):
        x, y = humanizer.edge_point(width, height)
        assert 0 <= x <= width and 0 <= y <= height
        on_vertical = abs(x - margin) < 1e-6 or abs(x - (width - margin)) < 1e-6
        on_horizontal = abs(y - margin) < 1e-6 or abs(y - (height - margin)) < 1e-6
        assert on_vertical or on_horizontal


def test_move_duration_is_bounded() -> None:
    humanizer = _humanizer()
    for distance in (2, 50, 200, 1000, 4000):
        duration = humanizer.move_duration(distance, 80.0)
        assert 0.12 <= duration <= 0.60
    assert humanizer.move_duration(0, 80.0) == 0.0


def test_move_path_is_curved_and_ends_at_target() -> None:
    humanizer = _humanizer()
    start = (100.0, 100.0)
    end = (600.0, 300.0)
    points, step_delay = humanizer.move_path(start, end, 0.4)
    assert len(points) >= 8
    assert step_delay > 0
    assert points[-1] == end

    # Maximum perpendicular deviation from the straight start->end line.
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = math.hypot(dx, dy)
    deviations = [
        abs((x - start[0]) * dy - (y - start[1]) * dx) / length for x, y in points
    ]
    assert max(deviations) > 1.0


def test_drag_points_have_a_small_wobble_and_exact_endpoint() -> None:
    humanizer = _humanizer()
    start = (100.0, 100.0)
    end = (100.0, 500.0)
    points = humanizer.drag_points(start, end, steps=20, max_lateral=2.0)
    assert points[-1] == end
    max_deviation = max(abs(x - 100.0) for x, _ in points)
    assert 0.1 < max_deviation <= 2.0 + 1e-6


def test_drag_paths_are_randomized() -> None:
    start = (100.0, 100.0)
    end = (100.0, 500.0)
    first = Humanizer("normal", rng=random.Random(1)).drag_points(start, end, 20, 2.0)
    second = Humanizer("normal", rng=random.Random(2)).drag_points(start, end, 20, 2.0)
    assert first != second


def test_drag_step_delay_is_bounded() -> None:
    humanizer = _humanizer()
    for _ in range(200):
        assert 0.02 * 0.85 <= humanizer.step_delay(0.02) <= 0.02 * 1.15


def test_drag_lateral_follows_profile() -> None:
    assert 0 < _humanizer("subtle").drag_lateral(1.0) <= 2.5
    assert 0 < _humanizer("normal").drag_lateral(2.0) <= 5.0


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

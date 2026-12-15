import threading
import time
from unittest.mock import patch

from PIL import Image

from module.automation import Automation
from module.automation import automation as automation_module


def _bare_automation() -> Automation:
    obj = object.__new__(Automation)
    obj.screenshot = Image.new("L", (8, 8))
    obj.last_screenshot_time = time.time()
    obj._interaction_seq = 0
    obj._screenshot_interaction_seq = 0
    return obj


def test_ensure_screenshot_reuses_fresh_frame_without_interaction() -> None:
    auto = _bare_automation()
    calls = []

    def fake_take_screenshot(*args, **kwargs):
        calls.append((args, kwargs))
        return Image.new("L", (8, 8))

    auto.take_screenshot = fake_take_screenshot
    with patch.object(automation_module.cfg, "get_value", return_value=0.25):
        assert auto.ensure_screenshot() is auto.screenshot
    assert calls == []


def test_ensure_screenshot_refreshes_after_interval_elapsed() -> None:
    auto = _bare_automation()
    auto.last_screenshot_time = time.time() - 1.0
    calls = []

    def fake_take_screenshot(*args, **kwargs):
        calls.append((args, kwargs))
        return Image.new("L", (4, 4))

    auto.take_screenshot = fake_take_screenshot
    with patch.object(automation_module.cfg, "get_value", return_value=0.25):
        result = auto.ensure_screenshot()
    assert len(calls) == 1
    assert result.size == (4, 4)


def test_ensure_screenshot_refreshes_after_interaction() -> None:
    auto = _bare_automation()
    auto._interaction_seq = 1
    calls = []

    def fake_take_screenshot(*args, **kwargs):
        calls.append((args, kwargs))
        return Image.new("L", (4, 4))

    auto.take_screenshot = fake_take_screenshot
    with patch.object(automation_module.cfg, "get_value", return_value=0.25):
        auto.ensure_screenshot()
    assert len(calls) == 1


def test_business_interactions_mark_frame_stale_except_pointer_helpers() -> None:
    auto = object.__new__(Automation)
    auto._interaction_seq = 0
    auto._input_lock = threading.RLock()
    auto._interaction_gate = threading.Event()
    auto._interaction_gate.set()

    class Handler:
        def mouse_click(self, *args, **kwargs):
            return "click"

        def mouse_to_blank(self, *args, **kwargs):
            return "blank"

        def mouse_move_path(self, *args, **kwargs):
            return "path"

    auto.input_handler = Handler()
    click = auto._run_business_interaction("mouse_click")
    blank = auto._run_business_interaction("mouse_to_blank")
    path = auto._run_business_interaction("mouse_move_path")

    assert click() == "click"
    assert auto._interaction_seq == 1
    assert blank() == "blank"
    assert auto._interaction_seq == 1
    assert path() == "path"
    assert auto._interaction_seq == 1


def test_take_screenshot_records_capture_interaction_sequence() -> None:
    auto = object.__new__(Automation)
    auto._screenshot_lock = threading.RLock()
    auto._interaction_seq = 7
    auto._screenshot_interaction_seq = 0
    auto.last_screenshot_time = 0
    auto.screenshot = None
    auto._latest_screenshot = None
    auto._latest_screenshot_monotonic = 0.0
    auto.wait_pause = lambda: None

    with patch.object(
        automation_module.ScreenShot,
        "take_screenshot",
        return_value=Image.new("L", (4, 4)),
    ):
        result = Automation.take_screenshot(auto, interval=0)

    assert result is not None
    assert auto._screenshot_interaction_seq == 7

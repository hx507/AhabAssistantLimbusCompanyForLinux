"""Linux input backend.

AALC's Linux build uses a nested X server (gamescope is recommended) for true
background operation.  gamescope gives the game its own X display; XTest
events injected into that display are real input there and are independent of
the desktop focus.

If the game is running directly on the desktop's XWayland display there is no
way for an X11 client to deliver keyboard input to an unfocused Wine window, so
AALC falls back to foreground mode: the game window is focused before each
input batch and synthetic events are sent with XSendEvent.
"""

from __future__ import annotations

import random
from time import sleep

import module.automation.humanize as humanize
from module.config import cfg
from module.game_and_screen import screen
from module.logger import log

from . import AbstractInput
from .scroll_swipe import build_windows_scroll_swipe_plan

_BUTTON_LEFT = 1
_BUTTON_WHEEL_UP = 4
_BUTTON_WHEEL_DOWN = 5

_SHIFTED_CHARS = {
    "!": "1",
    "@": "2",
    "#": "3",
    "$": "4",
    "%": "5",
    "^": "6",
    "&": "7",
    "*": "8",
    "(": "9",
    ")": "0",
    "_": "-",
    "+": "=",
    "{": "[",
    "}": "]",
    "|": "\\",
    ":": ";",
    '"': "'",
    "<": ",",
    ">": ".",
    "?": "/",
    "~": "`",
}


class LinuxInput(AbstractInput):
    """Shared implementation for the foreground/background input modes."""

    supports_mouse_path = True

    def __init__(self) -> None:
        super().__init__()
        self.use_post_message = True
        self._warned_no_nested = False

    # ------------------------------------------------------------------ mode
    @property
    def handle(self):
        return screen.handle

    def _mode(self) -> str:
        if getattr(self.handle, "nested", False):
            return "nested"
        if cfg.win_input_type == "background" and not self._warned_no_nested:
            self._warned_no_nested = True
            log.warning("未检测到 gamescope 嵌套显示，后台输入将退化为前台模式（会抢占游戏窗口焦点）")
        return "xsend"

    def set_active(self) -> None:
        if self._mode() == "nested":
            self.handle.set_input_focus()
            return
        try:
            self.handle.setForeground()
            self.handle.set_input_focus()
        except Exception as exc:
            log.debug(f"激活游戏窗口失败: {exc}")
        sleep(0.05)

    def get_mouse_position(self) -> tuple[int, int]:
        return self.handle.pointer_position()

    def _nested_point(self, x: int, y: int) -> tuple[int, int]:
        rect = self.handle.rect(True)
        return rect[0] + int(x), rect[1] + int(y)

    # ---------------------------------------------------------------- mouse
    def mouse_move_path(self, points, step_delay) -> bool:
        """Humanized pointer path; points are in game-window coordinates."""
        if not points:
            return False
        if self._mode() == "nested":
            self.handle.set_input_focus()
            for x, y in points:
                self.handle.xtest_motion(*self._nested_point(int(round(x)), int(round(y))))
                sleep(step_delay)
        else:
            self.set_active()
            for x, y in points:
                self.handle.send_motion(int(round(x)), int(round(y)))
                sleep(step_delay)
        self._last_pointer = (int(points[-1][0]), int(points[-1][1]))
        self.wait_pause()
        return True

    def mouse_click(self, x, y, times=1, move_back=False) -> bool:
        log.debug(f"点击位置:({x},{y})", stacklevel=2)
        self._last_pointer = (int(x), int(y))
        hover = humanize.hover_delay(0.12)
        hold = humanize.click_hold(0.03)
        gap = humanize.click_gap(0.03)
        if self._mode() == "nested":
            self.handle.set_input_focus()
            self.handle.xtest_motion(*self._nested_point(x, y))
            # Unity needs one frame of hover before accepting a click on modal buttons.
            sleep(hover)
            for _ in range(max(1, int(times))):
                self.handle.xtest_button(_BUTTON_LEFT, True)
                sleep(hold)
                self.handle.xtest_button(_BUTTON_LEFT, False)
                sleep(gap)
        else:
            self.set_active()
            self.handle.send_motion(x, y)
            sleep(hover)
            for _ in range(max(1, int(times))):
                self.handle.send_button(x, y, True)
                sleep(hold)
                self.handle.send_button(x, y, False)
                sleep(gap)
        self.wait_pause()
        return True

    def mouse_click_blank(self, coordinate=(1, 1), times=1, move_back=False) -> bool:
        log.debug("点击（1，1）空白位置", stacklevel=2)
        x = coordinate[0] + random.randint(0, 10)
        y = coordinate[1] + random.randint(0, 10)
        self.mouse_click(x, y, times=times)
        self.wait_pause()
        return True

    def mouse_to_blank(self, coordinate=(1, 1), move_back=False) -> None:
        # Background input deliberately does not move the real pointer.
        log.debug("鼠标移动到空白，避免遮挡（Linux 输入忽略）", stacklevel=2)
        self._last_pointer = (int(coordinate[0]), int(coordinate[1]))
        if self._mode() == "nested":
            self.handle.xtest_motion(*self._nested_point(*coordinate))
        self.wait_pause()

    def mouse_move(self, coordinate=(1, 1)) -> None:
        self._last_pointer = (int(coordinate[0]), int(coordinate[1]))
        if self._mode() == "nested":
            self.handle.set_input_focus()
            self.handle.xtest_motion(*self._nested_point(*coordinate))
        self.wait_pause()

    def _press(self, x: int, y: int) -> None:
        if self._mode() == "nested":
            self.handle.set_input_focus()
            self.handle.xtest_motion(*self._nested_point(x, y))
            sleep(0.12)
            self.handle.xtest_button(_BUTTON_LEFT, True)
        else:
            self.set_active()
            self.handle.send_motion(x, y)
            self.handle.send_button(x, y, True, state=0)

    def _move_pressed(self, x: int, y: int) -> None:
        if self._mode() == "nested":
            self.handle.xtest_motion(*self._nested_point(x, y))
        else:
            self.handle.send_motion(x, y, state=1)

    def _release(self, x: int, y: int) -> None:
        if self._mode() == "nested":
            self.handle.xtest_motion(*self._nested_point(x, y))
            self.handle.xtest_button(_BUTTON_LEFT, False)
        else:
            self.handle.send_button(x, y, False, state=0)

    def _drag_to(self, x: int, y: int, dx: int, dy: int, duration: float) -> None:
        steps = max(2, int(max(0.05, duration) / 0.02))
        for index in range(1, steps + 1):
            ratio = index / steps
            self._move_pressed(int(x + dx * ratio), int(y + dy * ratio))
            sleep(0.01)

    def mouse_drag(self, x, y, drag_time=0.1, dx=0, dy=0, move_back=True) -> None:
        self._press(x, y)
        if humanize.enabled() and bool(cfg.get_value("humanize_mouse_path", True)):
            steps = max(6, int(max(0.1, drag_time) / 0.02))
            height = self.handle.height(True) or 1080
            lateral = humanize.drag_lateral(height / 1080)
            points = humanize.drag_points((x, y), (x + dx, y + dy), steps, lateral)
            step_delay = max(0.01, drag_time / steps)
            for px, py in points:
                self._move_pressed(int(round(px)), int(round(py)))
                sleep(humanize.step_delay(step_delay))
        else:
            self._drag_to(x, y, dx, dy, drag_time)
        sleep(0.5)
        self._release(x + dx, y + dy)
        self._last_pointer = (int(x + dx), int(y + dy))
        self.wait_pause()

    def mouse_drag_stable(self, x, y, dy, duration=1.2, hold=0.3, move_back=False) -> None:
        """慢速拖拽并短暂按住终点。

        gamescope 偶尔会合并/丢弃过快的 XTest 指针移动事件；这里先悬停，
        按下后每 20ms 发一次移动，到终点保持一小段时间再松开。
        """
        log.debug(f"稳定拖拽: start=({x},{y}), dy={dy}", stacklevel=2)
        if self._mode() != "nested":
            self.mouse_drag(x, y, drag_time=duration, dy=dy, move_back=move_back)
            return
        self._last_pointer = (int(x), int(y + dy))
        self.handle.set_input_focus()
        self.handle.xtest_motion(*self._nested_point(x, y))
        sleep(max(0.2, humanize.hover_delay(0.2)))
        self.handle.xtest_button(_BUTTON_LEFT, True)
        sleep(max(0.1, humanize.click_hold(0.1)))
        steps = max(12, int(max(0.2, duration) / 0.02))
        if humanize.enabled() and bool(cfg.get_value("humanize_mouse_path", True)):
            height = self.handle.height(True) or 1080
            lateral = humanize.drag_lateral(height / 1080)
            points = humanize.drag_points((x, y), (x, y + dy), steps, lateral)
            for px, py in points:
                self.handle.xtest_motion(
                    *self._nested_point(int(round(px)), int(round(py)))
                )
                sleep(humanize.step_delay(0.02))
        else:
            for index in range(1, steps + 1):
                ratio = index / steps
                self.handle.xtest_motion(*self._nested_point(x, y + int(dy * ratio)))
                sleep(0.02)
        sleep(max(0.2, humanize.drag_hold(hold)))
        self.handle.xtest_button(_BUTTON_LEFT, False)
        self.wait_pause()

    def mouse_drag_down(self, x, y, reverse=1, move_back=True) -> None:
        scale = cfg.set_win_size / 1080
        self._press(x, y)
        end_y = y + int(300 * scale * reverse)
        self._drag_to(x, y, 0, end_y - y, 0.4)
        self._release(x, end_y)
        self.wait_pause()

    def mouse_drag_link(self, position: list, drag_time=0.1, move_back=False) -> None:
        if not position:
            return
        self._press(*position[0])
        for pos in position[1:]:
            self._drag_to(pos[0], pos[1], 0, 0, drag_time)
        self._release(*position[-1])
        self.wait_pause()

    def mouse_swipe_for_scroll(self, x, y, duration=0.3, dx=0, dy=0, move_back=True) -> None:
        plan, settle_duration = build_windows_scroll_swipe_plan(x, y, dx, dy, duration)
        self._press(*plan[0][0])
        for point, move_duration in plan[1:]:
            self._drag_to(point[0], point[1], 0, 0, move_duration)
        if settle_duration:
            sleep(settle_duration)
        self._release(*plan[-1][0])
        self.wait_pause()

    def mouse_scroll_at(self, x, y, direction: int = -3) -> bool:
        """在指定窗口坐标处滚动滚轮，用于列表/队伍选择等局部滚动区域。"""
        log.debug(f"鼠标在({x},{y})滚动滚轮", stacklevel=2)
        self._last_pointer = (int(x), int(y))
        button = _BUTTON_WHEEL_UP if direction > 0 else _BUTTON_WHEEL_DOWN
        hover = humanize.hover_delay(0.12)
        gap = humanize.scroll_interval(0.03)
        if self._mode() == "nested":
            self.handle.set_input_focus()
            self.handle.xtest_motion(*self._nested_point(x, y))
            sleep(hover)
            for _ in range(max(1, abs(int(direction)))):
                self.handle.xtest_button(button, True)
                self.handle.xtest_button(button, False)
                sleep(gap)
        else:
            self.set_active()
            self.handle.send_motion(x, y)
            sleep(hover)
            for _ in range(max(1, abs(int(direction)))):
                self.handle.send_button(x, y, True, button=button)
                self.handle.send_button(x, y, False, button=button)
                sleep(gap)
        self.wait_pause()
        return True

    def mouse_scroll(self, direction: int = -3) -> bool:
        log.debug("鼠标滚动滚轮", stacklevel=2)
        width = max(1, self.handle.width(True))
        height = max(1, self.handle.height(True))
        center_x, center_y = width // 2, height // 2
        self._last_pointer = (int(center_x), int(center_y))
        hover = humanize.hover_delay(0.12)
        gap = humanize.scroll_interval(0.03)
        if self._mode() == "nested":
            self.handle.set_input_focus()
            self.handle.xtest_motion(*self._nested_point(center_x, center_y))
            sleep(hover)
            button = _BUTTON_WHEEL_UP if direction > 0 else _BUTTON_WHEEL_DOWN
            for _ in range(max(1, abs(int(direction)))):
                self.handle.xtest_button(button, True)
                self.handle.xtest_button(button, False)
                sleep(gap)
        else:
            self.set_active()
            self.handle.send_motion(center_x, center_y)
            sleep(hover)
            button = _BUTTON_WHEEL_UP if direction > 0 else _BUTTON_WHEEL_DOWN
            for _ in range(max(1, abs(int(direction)))):
                self.handle.send_button(center_x, center_y, True, button=button)
                self.handle.send_button(center_x, center_y, False, button=button)
                sleep(gap)
        return True

    # --------------------------------------------------------------- keyboard
    def key_press(self, key):
        from module.game_and_screen.linux_x11 import keysym_for_key

        keysym = keysym_for_key(key)
        if keysym is None:
            log.warning(f"不支持的按键: {key}")
            return False
        keycode = self.handle.keycode(keysym)
        if not keycode:
            log.warning(f"无法映射按键: {key}")
            return False
        hold = humanize.key_hold(0.02)
        if self._mode() == "nested":
            self.handle.set_input_focus()
            self.handle.xtest_key(keycode, True)
            sleep(hold)
            self.handle.xtest_key(keycode, False)
        else:
            self.set_active()
            self.handle.send_key(keycode, True)
            sleep(hold)
            self.handle.send_key(keycode, False)
        return True

    def key_down(self, key: str) -> None:
        from module.game_and_screen.linux_x11 import keysym_for_key

        keysym = keysym_for_key(key)
        if keysym is None:
            return
        keycode = self.handle.keycode(keysym)
        if self._mode() == "nested":
            self.handle.set_input_focus()
            self.handle.xtest_key(keycode, True)
        else:
            self.set_active()
            self.handle.send_key(keycode, True)

    def key_up(self, key: str) -> None:
        from module.game_and_screen.linux_x11 import keysym_for_key

        keysym = keysym_for_key(key)
        if keysym is None:
            return
        keycode = self.handle.keycode(keysym)
        if self._mode() == "nested":
            self.handle.xtest_key(keycode, False)
        else:
            self.handle.send_key(keycode, False)

    def input_text(self, text: str):
        if not text:
            log.warning("未提供要粘贴的文本")
            return
        if self._mode() == "nested":
            self.handle.set_input_focus()
            self.handle.type_text(text)
            return
        self.set_active()
        self._send_text_keys(text)

    def _send_text_keys(self, text: str) -> None:
        from module.game_and_screen.linux_x11 import keysym_for_key

        for char in text:
            shifted = char.isupper() or char in _SHIFTED_CHARS
            if char.isalpha():
                name = char.lower()
            elif char in _SHIFTED_CHARS:
                name = _SHIFTED_CHARS[char]
            else:
                name = char
            keysym = keysym_for_key(name)
            if keysym is None:
                log.debug(f"跳过无法输入的字符: {char!r}")
                continue
            keycode = self.handle.keycode(keysym)
            if not keycode:
                continue
            self.handle.send_key(keycode, True, state=1 if shifted else 0)
            sleep(humanize.key_hold(0.02))
            self.handle.send_key(keycode, False, state=1 if shifted else 0)
            sleep(humanize.key_interval(0.03))


class Input(LinuxInput):
    """Foreground mode.  Kept as a separate class for configuration parity."""


class BackgroundInput(LinuxInput):
    """Background mode (XTest inside gamescope) or focus fallback."""


class WindowMoveInput(BackgroundInput):
    """Compatibility alias for the Windows window-move mode."""

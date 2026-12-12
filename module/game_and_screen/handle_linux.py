"""X11 (Linux) implementation of the game window handle."""

from __future__ import annotations

import os
from time import sleep, time

from module.config import cfg
from module.logger import log

from .linux_x11 import (
    GameProcessInfo,
    X11WindowManager,
    detect_nested_game_display,
)


class Handle:
    """Linux counterpart of the Windows game-window handle.

    The public surface intentionally mirrors ``handle_windows.Handle`` so the
    rest of the code base (including the task scripts) stays platform neutral.
    """

    _hwnd: int = 0
    _transparent = False

    def __init__(self):
        self._wm: X11WindowManager | None = None
        self._title = cfg.game_title_name
        self._class_name = ""
        self._nested = False
        self._game_process: GameProcessInfo | None = None
        self._last_detect = 0.0
        self._transparent = False
        self._kwin = None
        self._kwin_unavailable = False

    # ------------------------------------------------------------------ setup
    def _connect(self, display_name: str, xauthority: str | None, nested: bool) -> bool:
        try:
            wm = X11WindowManager(display_name, xauthority, nested=nested)
        except Exception as exc:
            log.debug(f"连接 X11 显示 {display_name} 失败: {exc}")
            return False
        old = self._wm
        self._wm = wm
        self._nested = nested
        if old is not None:
            old.close()
        log.info(f"使用 X11 显示 {display_name}{'（嵌套）' if nested else ''}")
        return True

    def _detect_display(self, force: bool = False) -> None:
        now = time()
        if not force and now - self._last_detect < 3.0:
            return
        self._last_detect = now
        self._game_process = detect_nested_game_display(cfg.game_process_name)
        if self._game_process is not None:
            if self._wm is not None and self._wm.display_name == self._game_process.display:
                return
            if self._connect(self._game_process.display, self._game_process.xauthority, nested=True):
                return
        if self._wm is None or self._wm.display_name != os.environ.get("DISPLAY", ":0"):
            if not self._connect(os.environ.get("DISPLAY", ":0"), None, nested=False):
                self._wm = None

    def _ensure_wm(self, force: bool = False) -> X11WindowManager | None:
        self._detect_display(force=force)
        if self._wm is None:
            log.error("未能连接到 X11 显示")
        return self._wm

    def init_handle(self, title: str = "LimbusCompany", class_name: str = "UnityWndClass") -> int:
        self._title = title or "LimbusCompany"
        self._class_name = class_name or ""
        win = None
        for attempt in range(3):
            wm = self._ensure_wm(force=attempt == 0)
            if wm is None:
                sleep(0.5)
                continue
            win = wm.find_window(self._title, self._class_name, timeout=1.0)
            if win is None:
                win = wm.find_window(self._title, None, timeout=0.3)
            if win is not None:
                break
            # Force display re-detection before the next attempt: the game may
            # have just been started inside gamescope.
            self._last_detect = 0.0
            sleep(0.5)
        if win is not None:
            self._wm.window = win
            self._hwnd = int(win.id)
            log.debug(f"获取到游戏窗口: {self._hwnd}，显示 {self._wm.display_name}")
        else:
            self._hwnd = 0
            log.error(f"未能获取到游戏窗口: {self._title}")
            try:
                names = []
                for candidate in self._wm.root.query_tree().children:
                    names.append(f"{candidate.id}:{candidate.get_wm_name()!r}")
                log.debug(f"顶层窗口列表: {names}")
            except Exception:
                pass
        return self._hwnd

    @property
    def hwnd(self) -> int:
        if self._hwnd == 0:
            if cfg.simulator:
                log.debug("模拟器模式下无法获取窗口句柄", stacklevel=3)
            else:
                self.init_handle(self._title, self._class_name)
        elif self._wm is None or not self._wm.is_window_valid(self._wm.window):
            log.warning(f"窗口句柄无效，可能窗口已关闭，重新获取, 当前句柄为 {self._hwnd}", stacklevel=3)
            self.init_handle(self._title, self._class_name)
        elif time() - self._last_detect > 3.0:
            # Re-check the display while running so a game started inside
            # gamescope after AALC is picked up automatically.
            self._detect_display()
            if self._wm is not None and self._wm.window is not None:
                self._hwnd = int(self._wm.window.id)
        return self._hwnd

    @property
    def window(self):
        return self._wm.window if self._wm is not None else None

    @property
    def isTransparent(self) -> bool:
        return self._transparent

    @property
    def isMinimized(self) -> bool:
        win = self.window
        if win is None or self._wm is None:
            return False
        return self._wm.is_minimized(win)

    @property
    def isActive(self) -> bool:
        win = self.window
        if win is None or self._wm is None:
            return False
        return self._wm.is_active(win)

    # -------------------------------------------------------------- geometry
    def rect(self, client: bool = False) -> tuple[int, int, int, int]:
        win = self.window
        if win is None or self._wm is None:
            return (0, 0, 0, 0)
        if client:
            return self._wm.client_rect(win)
        return self._wm.outer_rect(win)

    def width(self, client: bool = False) -> int:
        rect = self.rect(client)
        return max(0, rect[2] - rect[0])

    def height(self, client: bool = False) -> int:
        rect = self.rect(client)
        return max(0, rect[3] - rect[1])

    @property
    def monitor_info(self) -> dict:
        win = self.window
        if win is None or self._wm is None:
            return {
                "Monitor": (0, 0, 0, 0),
                "Work": (0, 0, 0, 0),
                "Flags": 0,
                "Device": "Unknown",
            }
        return self._wm.monitor_info(win)

    def monitor_size(self, get_work: bool = False) -> tuple[int, int]:
        rect = self.monitor_info["Work" if get_work else "Monitor"]
        return rect[2] - rect[0], rect[3] - rect[1]

    # ------------------------------------------------------------- operations
    def setForeground(self) -> None:
        if self._wm is not None and self.window is not None:
            self._wm.activate_window(self.window)

    def setMaximized(self, value: bool = True) -> None:
        if self._wm is not None and self.window is not None:
            self._wm.set_fullscreen(self.window, value)

    def switchFullScreenMode(self) -> bool:
        win = self.window
        if win is None or self._wm is None:
            return False
        try:
            prop = win.get_full_property(self._wm.atom("_NET_WM_STATE"), 0)
            current = prop is not None and self._wm.atom("_NET_WM_STATE_FULLSCREEN") in prop.value
        except Exception:
            current = False
        self._wm.set_fullscreen(win, not current)
        sleep(0.5)
        return True

    def restore(self) -> None:
        if self._wm is not None and self.window is not None:
            self._wm.map_window(self.window)

    def set_window_pos(self, x: int, y: int) -> None:
        if self._wm is not None and self.window is not None:
            self._wm.move_window(self.window, x, y)

    def set_window_transparent(self, transparent: bool = True) -> None:
        # True click-through is not available for XWayland clients under KWin.
        # Keep the flag so callers can still query the state, but do not try to
        # change the window shape.
        self._transparent = bool(transparent)

    def client_to_window(
        self,
        x: int,
        y: int,
        /,
        client_rect: tuple[int, int, int, int] | None = None,
        window_rect: tuple[int, int, int, int] | None = None,
    ) -> tuple[int, int]:
        if client_rect is None:
            client_rect = self.rect(True)
        if window_rect is None:
            window_rect = self.rect(False)
        return (x + window_rect[0] - client_rect[0], y + window_rect[1] - client_rect[1])

    def mouse_pos_to_client_mouse(self, x: int, y: int) -> tuple[int, int]:
        client_rect = self.rect(True)
        return (x - client_rect[0], y - client_rect[1])

    def bring_window_into_view(self, work_area: bool = False) -> None:
        win = self.window
        if win is None or self._wm is None:
            return
        if self._nested:
            return
        rect = self.rect(True)
        monitor_info = self.monitor_info
        left, top, right, bottom = monitor_info["Work"] if work_area else monitor_info["Monitor"]
        need_x, need_y = rect[0], rect[1]
        if rect[2] > right:
            need_x = right - (rect[2] - rect[0])
        elif rect[0] < left:
            need_x = left
        if rect[3] > bottom:
            need_y = bottom - (rect[3] - rect[1])
        elif rect[1] < top:
            need_y = top
        if need_x != rect[0] or need_y != rect[1]:
            self.set_window_pos(need_x, need_y)

    def is_window_valid(self) -> bool:
        return self._wm is not None and self.window is not None and self._wm.is_window_valid(self.window)

    # ------------------------------------------------------------ cosmetics
    def reduce_miscontact(self, pos_style: str) -> None:
        if self._wm is None or self.window is None:
            return
        self._wm.set_borderless(self.window, True)
        if not cfg.background_click:
            self._wm.set_above(self.window, True)

    def adjust_win_size(self, set_win_size: tuple[int, int] = (1920, 1080)) -> None:
        if self._wm is None or self.window is None:
            return
        width, height = set_win_size
        self._wm.resize_window(self.window, int(width), int(height))

    def adjust_win_position(self, set_win_position: str = "free") -> None:
        if self._wm is None or self.window is None:
            return
        if set_win_position == "free":
            return
        monitor_info = self.monitor_info
        left, top, right, bottom = monitor_info["Work"] if not cfg.background_click else monitor_info["Monitor"]
        width = self.width(True)
        height = self.height(True)
        positions = {
            "left_top": (left, top),
            "right_top": (right - width, top),
            "left_bottom": (left, bottom - height),
            "right_bottom": (right - width, bottom - height),
            "center": (left + (right - left - width) // 2, top + (bottom - top - height) // 2),
        }
        pos = positions.get(set_win_position)
        if pos is None:
            log.error(f"未知的窗口位置选项: {set_win_position}")
            return
        self.set_window_pos(*pos)

    def reset_win(self, activate: bool = True) -> bool:
        if self._wm is None or self.window is None:
            return False
        try:
            self._wm.set_borderless(self.window, False)
            self._wm.set_above(self.window, False)
            self.set_window_transparent(False)
            self._wm.map_window(self.window)
        except Exception as exc:
            log.error(f"重置窗口失败: {exc}")
            return False
        log.debug("重置游戏窗口完成")
        return True

    # ------------------------------------------------------------- screenshot
    def capture(self):
        if self._wm is None or self.window is None:
            return None
        if self._nested:
            image = self._capture_gamescope()
            if image is not None:
                return image
        return self._wm.capture_window(self.window)

    def _capture_gamescope(self):
        if self._kwin_unavailable:
            return None
        if self._kwin is None:
            desktop = (os.environ.get("XDG_CURRENT_DESKTOP") or "") + (os.environ.get("KDE_FULL_SESSION") or "")
            if "kde" not in desktop.lower():
                self._kwin_unavailable = True
                return None
            try:
                from .kwin_capture import KWinCapture

                self._kwin = KWinCapture()
            except Exception as exc:
                log.debug(f"初始化 KWin 截图失败: {exc}")
                self._kwin_unavailable = True
                return None
        try:
            image = self._kwin.capture(self._title)
        except Exception as exc:
            log.debug(f"KWin 截图失败: {exc}")
            return None
        if image is None:
            return None
        from .kwin_capture import normalize_capture

        return normalize_capture(image, self.width(True), self.height(True))

    # ------------------------------------------------------------------ input
    @property
    def nested(self) -> bool:
        return self._nested

    @property
    def display_name(self) -> str:
        return self._wm.display_name if self._wm is not None else ""

    def xtest_motion(self, x: int, y: int) -> None:
        if self._wm is not None:
            self._wm.xtest_motion(x, y)

    def xtest_button(self, button: int, press: bool) -> None:
        if self._wm is not None:
            self._wm.xtest_button(button, press)

    def xtest_key(self, keycode: int, press: bool) -> None:
        if self._wm is not None:
            self._wm.xtest_key(keycode, press)

    def send_button(self, x: int, y: int, press: bool, button: int = 1, state: int = 0) -> None:
        if self._wm is not None and self.window is not None:
            self._wm.send_button(self.window, x, y, press, button=button, state=state)

    def send_motion(self, x: int, y: int, state: int = 0) -> None:
        if self._wm is not None and self.window is not None:
            self._wm.send_motion(self.window, x, y, state=state)

    def send_key(self, keycode: int, press: bool, state: int = 0) -> None:
        if self._wm is not None and self.window is not None:
            self._wm.send_key(self.window, keycode, press, state=state)

    def keycode(self, keysym: int) -> int:
        if self._wm is None:
            return 0
        return self._wm.keycode(keysym)

    def set_input_focus(self) -> None:
        if self._wm is not None and self.window is not None:
            self._wm.set_input_focus(self.window)

    def pointer_position(self) -> tuple[int, int]:
        """Return the pointer position on the game's X display."""
        if self._wm is None:
            return (0, 0)
        try:
            pointer = self._wm.root.query_pointer()
            return (int(pointer.root_x), int(pointer.root_y))
        except Exception:
            return (0, 0)

    def type_text(self, text: str) -> None:
        if self._wm is None or self.window is None:
            return
        from .linux_x11 import type_text_with_x11

        type_text_with_x11(self._wm, self.window, text)

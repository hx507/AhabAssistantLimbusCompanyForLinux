"""Linux X11 backend for window management, screenshots and input.

The game normally runs under Proton, which is an XWayland client of the
desktop session.  In that case window handling and screenshots work with plain
X11 calls, while input has to go through a Wine-side helper because KWin does
not deliver synthetic keyboard events to an unfocused XWayland window.

If the game is started inside a nested X server (gamescope, Xephyr, Xvfb, ...)
the game's process environment points at that nested display.  Input can then
be injected with XTest inside the nested server, which is independent of the
desktop focus and does not require any Windows-side helper.
"""

from __future__ import annotations

import os
import sys
import time
from dataclasses import dataclass

import psutil
from PIL import Image
from Xlib import XK, X, display, error
from Xlib.ext import randr, xtest
from Xlib.protocol import event

from module.logger import log
from utils.process_utils import iter_game_processes

IS_LINUX = sys.platform.startswith("linux")

_NET_WM_STATE = "_NET_WM_STATE"
_NET_WM_STATE_ABOVE = "_NET_WM_STATE_ABOVE"
_NET_WM_STATE_FULLSCREEN = "_NET_WM_STATE_FULLSCREEN"
_NET_WM_STATE_HIDDEN = "_NET_WM_STATE_HIDDEN"
_NET_ACTIVE_WINDOW = "_NET_ACTIVE_WINDOW"
_NET_WM_PID = "_NET_WM_PID"
_NET_WORKAREA = "_NET_WORKAREA"
_MOTIF_WM_HINTS = "_MOTIF_WM_HINTS"
_NET_FRAME_EXTENTS = "_NET_FRAME_EXTENTS"

# X11 button numbers
BUTTON_LEFT = 1
BUTTON_RIGHT = 3
BUTTON_WHEEL_UP = 4
BUTTON_WHEEL_DOWN = 5

# Key names used by the task code, mapped to X keysyms.
KEY_SYMS = {
    "a": XK.XK_a,
    "b": XK.XK_b,
    "c": XK.XK_c,
    "d": XK.XK_d,
    "e": XK.XK_e,
    "f": XK.XK_f,
    "g": XK.XK_g,
    "h": XK.XK_h,
    "i": XK.XK_i,
    "j": XK.XK_j,
    "k": XK.XK_k,
    "l": XK.XK_l,
    "m": XK.XK_m,
    "n": XK.XK_n,
    "o": XK.XK_o,
    "p": XK.XK_p,
    "q": XK.XK_q,
    "r": XK.XK_r,
    "s": XK.XK_s,
    "t": XK.XK_t,
    "u": XK.XK_u,
    "v": XK.XK_v,
    "w": XK.XK_w,
    "x": XK.XK_x,
    "y": XK.XK_y,
    "z": XK.XK_z,
    "0": XK.XK_0,
    "1": XK.XK_1,
    "2": XK.XK_2,
    "3": XK.XK_3,
    "4": XK.XK_4,
    "5": XK.XK_5,
    "6": XK.XK_6,
    "7": XK.XK_7,
    "8": XK.XK_8,
    "9": XK.XK_9,
    "enter": XK.XK_Return,
    "return": XK.XK_Return,
    "esc": XK.XK_Escape,
    "escape": XK.XK_Escape,
    "space": XK.XK_space,
    "tab": XK.XK_Tab,
    "shift": XK.XK_Shift_L,
    "ctrl": XK.XK_Control_L,
    "control": XK.XK_Control_L,
    "alt": XK.XK_Alt_L,
    "up": XK.XK_Up,
    "down": XK.XK_Down,
    "left": XK.XK_Left,
    "right": XK.XK_Right,
    "home": XK.XK_Home,
    "end": XK.XK_End,
    "pageup": XK.XK_Page_Up,
    "pagedown": XK.XK_Page_Down,
    "insert": XK.XK_Insert,
    "delete": XK.XK_Delete,
}

# Printable ASCII characters that can be typed with a US keymap.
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
_UNSHIFTED_CHARS = {
    "-": XK.XK_minus,
    "=": XK.XK_equal,
    "[": XK.XK_bracketleft,
    "]": XK.XK_bracketright,
    "\\": XK.XK_backslash,
    ";": XK.XK_semicolon,
    "'": XK.XK_apostrophe,
    ",": XK.XK_comma,
    ".": XK.XK_period,
    "/": XK.XK_slash,
    "`": XK.XK_grave,
    " ": XK.XK_space,
}


def _open_display(name: str | None, xauthority: str | None = None) -> display.Display:
    """Open an X display, optionally with the authority file of another process."""
    old_auth = os.environ.get("XAUTHORITY")
    usable_auth = xauthority if xauthority and os.path.isfile(xauthority) else None
    try:
        if usable_auth:
            os.environ["XAUTHORITY"] = usable_auth
        return display.Display(name)
    finally:
        if usable_auth:
            if old_auth is None:
                os.environ.pop("XAUTHORITY", None)
            else:
                os.environ["XAUTHORITY"] = old_auth


def _window_title(win) -> str:
    try:
        title = win.get_full_property(win.display.intern_atom("_NET_WM_NAME"), 0)
        if title is not None:
            value = title.value
            if isinstance(value, bytes):
                return value.decode("utf-8", "replace")
            return str(value)
    except Exception:
        pass
    try:
        return win.get_wm_name() or ""
    except Exception:
        return ""


def _window_class(win) -> str:
    try:
        cls = win.get_wm_class()
        if cls:
            return cls[1]
    except Exception:
        pass
    return ""


def _iter_windows(root):
    """Depth-first walk over the window tree, yielding mapped windows."""
    stack = [root]
    seen = set()
    while stack:
        win = stack.pop()
        if win.id in seen:
            continue
        seen.add(win.id)
        try:
            attrs = win.get_attributes()
            if attrs.map_state != X.IsViewable:
                continue
        except Exception:
            continue
        yield win
        try:
            children = win.query_tree().children
        except Exception:
            continue
        stack.extend(reversed(children))


@dataclass
class GameProcessInfo:
    pid: int
    display: str
    xauthority: str | None
    name: str

    @property
    def nested(self) -> bool:
        return self.display != os.environ.get("DISPLAY")


def find_game_process(process_name: str) -> GameProcessInfo | None:
    """Find the running game process and the X display it uses.

    Only the real game process is considered.  Steam/Proton launch helpers also
    carry the executable name in their arguments, but their ``DISPLAY`` is not
    the nested gamescope display.
    """
    fallback: GameProcessInfo | None = None
    for proc in iter_game_processes(process_name):
        try:
            env = proc.environ()
            disp = env.get("DISPLAY")
            if not disp:
                continue
            info = GameProcessInfo(
                pid=int(proc.pid),
                display=disp,
                xauthority=env.get("XAUTHORITY"),
                name=str(proc.info.get("name") or ""),
            )
            if env.get("WINEPREFIX") or env.get("WINEDLLPATH"):
                return info
            if fallback is None:
                fallback = info
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return fallback

def detect_nested_game_display(process_name: str) -> GameProcessInfo | None:
    info = find_game_process(process_name)
    if info is not None and info.display != os.environ.get("DISPLAY"):
        return info
    return None


class X11WindowManager:
    """Thin wrapper around one X display used by the game."""

    def __init__(self, display_name: str | None = None, xauthority: str | None = None, *, nested: bool = False):
        self.display_name = display_name or os.environ.get("DISPLAY", ":0")
        self.xauthority = xauthority
        self.nested = nested
        self.display = _open_display(self.display_name, xauthority)
        self.screen = self.display.screen()
        self.root = self.screen.root
        self._atoms: dict[str, int] = {}
        self._window = None

    # ------------------------------------------------------------------ atoms
    def atom(self, name: str) -> int:
        if name not in self._atoms:
            self._atoms[name] = self.display.intern_atom(name)
        return self._atoms[name]

    def close(self) -> None:
        try:
            self.display.close()
        except Exception:
            pass

    # ------------------------------------------------------------------ window
    @property
    def window(self):
        return self._window

    @window.setter
    def window(self, value) -> None:
        self._window = value

    def window_from_id(self, window_id: int):
        return self.display.create_resource_object("window", int(window_id))

    def find_window(self, title: str, class_name: str | None = None, timeout: float = 0.0):
        """Find a top-level client window by title/class."""
        deadline = time.monotonic() + max(0.0, timeout)
        while True:
            fallback = None
            for win in _iter_windows(self.root):
                win_title = _window_title(win)
                win_class = _window_class(win)
                title_match = win_title == title or (title and win_title.startswith(title))
                class_match = bool(class_name and win_class == class_name)
                if title_match and (class_match or not class_name):
                    return win
                if title_match and fallback is None:
                    fallback = win
            if fallback is not None:
                return fallback
            if time.monotonic() >= deadline:
                return None
            time.sleep(0.1)

    def is_window_valid(self, win) -> bool:
        try:
            win.get_attributes()
            return True
        except (error.BadWindow, error.BadDrawable, Exception):
            return False

    def client_rect(self, win) -> tuple[int, int, int, int]:
        if win is None:
            return (0, 0, 0, 0)
        try:
            geom = win.get_geometry()
            pos = win.translate_coords(self.root, 0, 0)
            return (pos.x, pos.y, pos.x + geom.width, pos.y + geom.height)
        except Exception:
            return (0, 0, 0, 0)

    def _frame_extents(self, win) -> tuple[int, int, int, int]:
        try:
            prop = win.get_full_property(self.atom(_NET_FRAME_EXTENTS), X.AnyPropertyType)
            if prop is not None and len(prop.value) >= 4:
                return tuple(int(x) for x in prop.value[:4])
        except Exception:
            pass
        return (0, 0, 0, 0)

    def outer_rect(self, win) -> tuple[int, int, int, int]:
        left, right, top, bottom = self._frame_extents(win)
        x1, y1, x2, y2 = self.client_rect(win)
        return (x1 - left, y1 - top, x2 + right, y2 + bottom)

    def monitor_info(self, win) -> dict:
        rect = self.client_rect(win)
        monitors = []
        try:
            reply = randr.get_monitors(self.root)
            monitors = [
                (int(m.x), int(m.y), int(m.x + m.width_in_pixels), int(m.y + m.height_in_pixels))
                for m in reply.monitors
            ]
        except Exception:
            pass
        if not monitors:
            monitors = [(0, 0, self.screen.width_in_pixels, self.screen.height_in_pixels)]
        cx = (rect[0] + rect[2]) // 2
        cy = (rect[1] + rect[3]) // 2
        chosen = monitors[0]
        for mon in monitors:
            if mon[0] <= cx < mon[2] and mon[1] <= cy < mon[3]:
                chosen = mon
                break
        else:
            chosen = min(
                monitors,
                key=lambda m: (max(m[0] - cx, 0, cx - m[2]) ** 2 + max(m[1] - cy, 0, cy - m[3]) ** 2),
            )
        work = chosen
        try:
            prop = self.root.get_full_property(self.atom(_NET_WORKAREA), X.AnyPropertyType)
            if prop is not None and len(prop.value) >= 4:
                wx, wy, ww, wh = (int(v) for v in prop.value[:4])
                x1 = max(chosen[0], wx)
                y1 = max(chosen[1], wy)
                x2 = min(chosen[2], wx + ww)
                y2 = min(chosen[3], wy + wh)
                if x2 - x1 > 100 and y2 - y1 > 100:
                    work = (x1, y1, x2, y2)
        except Exception:
            pass
        return {"Monitor": chosen, "Work": work, "Flags": 0, "Device": self.display_name}

    def monitor_size(self, win, get_work: bool = False) -> tuple[int, int]:
        rect = self.monitor_info(win)["Work" if get_work else "Monitor"]
        return rect[2] - rect[0], rect[3] - rect[1]

    def get_window_pid(self, win) -> int | None:
        try:
            prop = win.get_full_property(self.atom(_NET_WM_PID), X.AnyPropertyType)
            if prop is not None and prop.value:
                return int(prop.value[0])
        except Exception:
            pass
        return None

    # ------------------------------------------------------------- operations
    def move_window(self, win, x: int, y: int) -> None:
        try:
            win.configure(x=int(x), y=int(y))
            self.display.flush()
        except Exception as exc:
            log.debug(f"移动窗口失败: {exc}")

    def resize_window(self, win, width: int, height: int) -> None:
        try:
            win.configure(width=int(width), height=int(height))
            self.display.flush()
        except Exception as exc:
            log.debug(f"调整窗口大小失败: {exc}")

    def raise_window(self, win) -> None:
        try:
            win.configure(stack_mode=X.Above)
            self.display.flush()
        except Exception as exc:
            log.debug(f"提升窗口失败: {exc}")

    def activate_window(self, win) -> None:
        if win is None:
            return
        if self.nested:
            self.set_input_focus(win)
            self.raise_window(win)
            return
        try:
            data = [1, X.CurrentTime, 0, 0, 0]
            ev = event.ClientMessage(
                window=win,
                client_type=self.atom(_NET_ACTIVE_WINDOW),
                data=(32, data),
            )
            self.root.send_event(ev, event_mask=X.SubstructureRedirectMask | X.SubstructureNotifyMask)
            self.display.flush()
            self.raise_window(win)
            return
        except Exception:
            pass
        try:
            win.set_input_focus(X.RevertToParent, X.CurrentTime)
            self.display.flush()
        except Exception as exc:
            log.debug(f"激活窗口失败: {exc}")

    def map_window(self, win) -> None:
        try:
            win.map()
            self.display.flush()
        except Exception as exc:
            log.debug(f"恢复窗口失败: {exc}")

    def iconify_window(self, win) -> None:
        try:
            data = [X.IconicState, 0, 0, 0, 0]
            ev = event.ClientMessage(
                window=win,
                client_type=self.atom("WM_CHANGE_STATE"),
                data=(32, data),
            )
            self.root.send_event(ev, event_mask=X.SubstructureRedirectMask | X.SubstructureNotifyMask)
            self.display.flush()
        except Exception as exc:
            log.debug(f"最小化窗口失败: {exc}")

    def is_minimized(self, win) -> bool:
        if win is None:
            return False
        try:
            prop = win.get_full_property(self.atom(_NET_WM_STATE), X.AnyPropertyType)
            if prop is not None and self.atom(_NET_WM_STATE_HIDDEN) in prop.value:
                return True
        except Exception:
            pass
        try:
            state = win.get_full_property(self.atom("WM_STATE"), X.AnyPropertyType)
            if state is not None and state.value and int(state.value[0]) == X.IconicState:
                return True
        except Exception:
            pass
        return False

    def is_active(self, win) -> bool:
        if win is None:
            return False
        try:
            prop = self.root.get_full_property(self.atom(_NET_ACTIVE_WINDOW), X.AnyPropertyType)
            if prop is not None and prop.value:
                return int(prop.value[0]) == int(win.id)
        except Exception:
            pass
        try:
            focus = self.display.get_input_focus().focus
            while focus not in (0, self.root, None):
                if int(focus.id) == int(win.id):
                    return True
                parent = focus.query_tree().parent
                if parent is None or parent.id == self.root.id:
                    break
                focus = parent
        except Exception:
            pass
        return False

    def _set_wm_state(self, win, atom_name: str, add: bool, prop1: int = 0, prop2: int = 0) -> None:
        try:
            data = [1 if add else 0, self.atom(atom_name), prop1, prop2, 0]
            ev = event.ClientMessage(
                window=win,
                client_type=self.atom(_NET_WM_STATE),
                data=(32, data),
            )
            self.root.send_event(ev, event_mask=X.SubstructureRedirectMask | X.SubstructureNotifyMask)
            self.display.flush()
        except Exception as exc:
            log.debug(f"设置窗口状态 {atom_name} 失败: {exc}")

    def set_above(self, win, value: bool = True) -> None:
        self._set_wm_state(win, _NET_WM_STATE_ABOVE, value)

    def set_fullscreen(self, win, value: bool = True) -> None:
        self._set_wm_state(win, _NET_WM_STATE_FULLSCREEN, value)

    def set_borderless(self, win, value: bool = True) -> None:
        try:
            data = [2, 0, 0 if value else 1, 0, 0]
            win.change_property(self.atom(_MOTIF_WM_HINTS), self.atom(_MOTIF_WM_HINTS), 32, data)
            self.display.flush()
        except Exception as exc:
            log.debug(f"设置无边框失败: {exc}")

    def set_input_focus(self, win) -> None:
        try:
            win.set_input_focus(X.RevertToParent, X.CurrentTime)
            self.display.flush()
        except Exception as exc:
            log.debug(f"设置输入焦点失败: {exc}")

    # -------------------------------------------------------------- screenshots
    def capture_window(self, win) -> Image.Image:
        geom = win.get_geometry()
        raw = win.get_image(0, 0, geom.width, geom.height, X.ZPixmap, 0xFFFFFFFF)
        image = Image.frombuffer("RGB", (geom.width, geom.height), raw.data, "raw", "BGRX", 0, 1)
        return image.convert("RGB")

    # --------------------------------------------------------------- synthetic
    def send_button(self, win, x: int, y: int, press: bool, button: int = BUTTON_LEFT, state: int = 0) -> None:
        x1, y1, _, _ = self.client_rect(win)
        root_x, root_y = x1 + int(x), y1 + int(y)
        ev = (event.ButtonPress if press else event.ButtonRelease)(
            time=X.CurrentTime,
            root=self.root,
            window=win,
            same_screen=1,
            child=X.NONE,
            root_x=root_x,
            root_y=root_y,
            event_x=int(x),
            event_y=int(y),
            state=state,
            detail=button,
        )
        win.send_event(ev, propagate=False, event_mask=0)
        self.display.flush()

    def send_motion(self, win, x: int, y: int, state: int = 0) -> None:
        x1, y1, _, _ = self.client_rect(win)
        ev = event.MotionNotify(
            time=X.CurrentTime,
            root=self.root,
            window=win,
            same_screen=1,
            child=X.NONE,
            root_x=x1 + int(x),
            root_y=y1 + int(y),
            event_x=int(x),
            event_y=int(y),
            state=state,
            detail=0,
        )
        win.send_event(ev, propagate=False, event_mask=0)
        self.display.flush()

    def send_key(self, win, keycode: int, press: bool, state: int = 0) -> None:
        ev = (event.KeyPress if press else event.KeyRelease)(
            time=X.CurrentTime,
            root=self.root,
            window=win,
            same_screen=1,
            child=X.NONE,
            root_x=0,
            root_y=0,
            event_x=0,
            event_y=0,
            state=state,
            detail=keycode,
        )
        win.send_event(ev, propagate=False, event_mask=0)
        self.display.flush()

    def keycode(self, keysym: int) -> int:
        return int(self.display.keysym_to_keycode(keysym))

    # ---------------------------------------------------------------- xtest
    def _xtest(self, event_type: int, detail: int = 0, x: int = 0, y: int = 0) -> None:
        xtest.fake_input(self.display, event_type, detail=detail, x=int(x), y=int(y))
        self.display.flush()

    def xtest_motion(self, x: int, y: int) -> None:
        self._xtest(X.MotionNotify, x=int(x), y=int(y))

    def xtest_button(self, button: int, press: bool) -> None:
        self._xtest(X.ButtonPress if press else X.ButtonRelease, detail=button)

    def xtest_key(self, keycode: int, press: bool) -> None:
        self._xtest(X.KeyPress if press else X.KeyRelease, detail=keycode)


def keysym_for_key(name: str) -> int | None:
    return KEY_SYMS.get(name.lower())


def type_text_with_x11(wm: X11WindowManager, win, text: str) -> None:
    """Type printable ASCII text inside a nested X display."""
    shift_code = wm.keycode(XK.XK_Shift_L)
    for char in text:
        shifted = False
        if char.isalpha():
            keysym = XK.string_to_keysym(char.lower())
            shifted = char.isupper()
        elif char.isdigit():
            keysym = XK.string_to_keysym(char)
        elif char in _SHIFTED_CHARS:
            keysym = XK.string_to_keysym(_SHIFTED_CHARS[char])
            shifted = True
        elif char in _UNSHIFTED_CHARS:
            keysym = _UNSHIFTED_CHARS[char]
        else:
            keysym = XK.string_to_keysym(char)
        keycode = wm.keycode(keysym) if keysym else 0
        if not keycode:
            continue
        if shifted:
            wm.xtest_key(shift_code, True)
        wm.xtest_key(keycode, True)
        time.sleep(0.01)
        wm.xtest_key(keycode, False)
        if shifted:
            wm.xtest_key(shift_code, False)
        time.sleep(0.02)

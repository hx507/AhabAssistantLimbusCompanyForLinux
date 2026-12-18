import sys
from time import sleep
from typing import TYPE_CHECKING, Callable

from module.config import cfg
from module.logger import log
from utils.singletonmeta import SingletonMeta

if TYPE_CHECKING:
    from .game import Game

if sys.platform == "win32":
    from .handle_windows import Handle
else:
    from .handle_linux import Handle


class Screen(metaclass=SingletonMeta):
    def __init__(self, title: str, game: "Game"):
        self.title = title
        self.game = game
        self.handle = Handle()
        self._stop_callback: Callable[[], None] | None = None

    def set_stop_callback(self, callback: Callable[[], None] | None) -> None:
        self._stop_callback = callback

    def init_handle(self) -> bool:
        try:
            for attempt in range(3):
                self.handle.init_handle(self.title)
                if self.handle.hwnd:
                    return True
                if attempt < 2:
                    sleep(1)
            log.info(f"未能获取到游戏窗口: {self.title},尝试启动游戏")
            self.game.start_game()
            sleep(30)
            self.handle.init_handle(self.title)

            if self.handle.hwnd == 0:
                log.error(f"未能获取到游戏窗口: {self.title}")
                self.game.start_game()
                return False
            else:
                return True
        except Exception as e:
            log.error(f"未能获取到游戏窗口: {e}")
            self.game.start_game()
            return False

    def set_win(self) -> None:
        """设置窗口大小与位置"""

        def _set_win():
            # 如果窗口最小化或不可见，先将其恢复
            if self.handle.isMinimized or (not self.handle.isActive and not cfg.background_click):
                self.handle.restore()
            # 将窗口设为活动窗口
            if not cfg.background_click:
                self.handle.setForeground()
            self.set_win_size = cfg.set_win_size
            self.set_win_position = cfg.set_win_position
            if cfg.set_windows:
                self.check_win_size(self.set_win_size)
                self.handle.reduce_miscontact(self.set_win_position)
                self.handle.adjust_win_size((int(self.set_win_size * 16 / 9), self.set_win_size))
                self.handle.adjust_win_position(self.set_win_position)

        self._adopt_linux_resolution()
        _set_win()
        while True:
            try:
                width = self.handle.width(True)
                height = self.handle.height(True)
                if width != int(cfg.set_win_size * 16 / 9) or height != cfg.set_win_size:
                    _set_win()
                    sleep(1)
                else:
                    break
            except Exception as e:
                log.error(f"设置窗口出错: {e}")

    def _adopt_linux_resolution(self) -> None:
        """On Linux under gamescope, use the game's native X11 resolution."""
        if sys.platform != "linux" or not getattr(self.handle, "nested", False):
            return
        width = self.handle.width(True)
        height = self.handle.height(True)
        if width <= 0 or height <= 0:
            return
        if abs(width / height - 16 / 9) > 0.01:
            return
        if height not in {720, 900, 1080, 1440, 1800, 2160}:
            return
        if int(cfg.set_win_size) != height:
            log.info(f"检测到 gamescope 游戏分辨率 {width}x{height}，自动采用该分辨率")
            cfg.set_value("set_win_size", height)

    def check_win_size(self, set_win_size: int) -> None:
        """检查窗口大小是否合适，若不合适则切换全屏再切换回窗口模式"""
        try:
            screen_width, screen_height = self.handle.monitor_size(
                not cfg.background_click  # 前台模式使用工作区大小
            )
            if cfg.win_input_type != "window_move":
                if screen_width < set_win_size * 16 / 9 or screen_height < set_win_size:
                    log.error("屏幕分辨率过低，请重新设定分辨率，或考虑使用后台增强模式")
                    log.debug(f"窗口所在的屏幕分辨率: {screen_width}x{screen_height}")
                    if not cfg.background_click:
                        screen_width, screen_height = self.handle.monitor_size(False)
                        if screen_width >= set_win_size * 16 / 9 and screen_height >= set_win_size:
                            log.info("当前屏幕全尺寸可考虑使用后台输入模式")
                    if self._stop_callback is not None:
                        self._stop_callback()
                    sleep(1)  # 等待结束
                    return

            if getattr(self.handle, "nested", False):
                # gamescope's nested window is the virtual screen; there is no
                # window manager to toggle fullscreen with.
                return

            # 如果全屏，则切回窗口
            width = self.handle.width()
            height = self.handle.height()
            screen_width, screen_height = self.handle.monitor_size()
            if width == screen_width and height == screen_height:
                if cfg.set_win_position == "free":
                    win_pos = self.handle.rect()[:2]
                self.handle.switchFullScreenMode()
                sleep(0.5)
                # 进行判断如果还是全屏，再执行一次操作
                width = self.handle.width()
                height = self.handle.height()
                if width == screen_width and height == screen_height:
                    self.handle.switchFullScreenMode()
                    sleep(0.5)
                if cfg.set_win_position == "free":
                    self.handle.set_window_pos(*win_pos)
                    sleep(0.1)
        except Exception as e:
            log.error(f"检查屏幕分辨率失败: {e}")

    def reset_win(self, activate: bool = True) -> bool:
        """重置窗口。

        任务结束链路会传 activate=False，只恢复窗口样式，不重新抢占前台焦点。
        """
        try:
            return self.handle.reset_win(activate=activate)
        except Exception as e:
            log.error(f"重置窗口失败: {e}")
            return False

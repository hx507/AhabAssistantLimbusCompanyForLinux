import os
import shutil
import subprocess
import sys
import webbrowser
from time import sleep, time

import psutil

from module.config import cfg
from utils.os_flags import IS_WINDOWS
from utils.process_utils import game_process_matches, iter_game_processes
from utils.singletonmeta import SingletonMeta

IS_LINUX = sys.platform.startswith("linux")

if IS_WINDOWS:
    import win32gui


class Game(metaclass=SingletonMeta):
    def __init__(self, logger):
        self.game_path = cfg.game_path
        self.game_url = "steam://rungameid/1973530"
        self.log = logger
        self.process_name = cfg.game_process_name
        self.game_path_exists = True
        self.last_check_time = None
        self.check_in_short_time = 0

    def _find_linux_process(self):
        yield from iter_game_processes(self.process_name)

    def check_game_alive(self):
        """检查游戏是否存活：进程与主窗口都在才算存活。"""
        if IS_LINUX:
            return self._check_game_alive_linux()

        for proc in psutil.process_iter(["name", "pid", "cmdline"]):
            try:
                if game_process_matches(proc, self.process_name, proc.info):
                    if win32gui.FindWindow("UnityWndClass", cfg.game_title_name):
                        self.log.debug(f"游戏已启动：{self.process_name}，进程ID：{proc.pid}")
                        return True
                    if time() - proc.create_time() < 180:
                        return True
                    self.log.warning(f"发现无窗口的僵尸游戏进程 {proc.pid}，正在清理")
                    psutil.Process(proc.pid).kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        return False

    def _check_game_alive_linux(self) -> bool:
        candidates = list(self._find_linux_process())
        if not candidates:
            return False
        try:
            from module.game_and_screen import screen

            if screen.handle.hwnd:
                self.log.debug(f"游戏已启动：{self.process_name}")
                return True
        except Exception:
            pass
        for proc in candidates:
            try:
                if time() - proc.create_time() < 180:
                    return True
                self.log.warning(f"发现无窗口的僵尸游戏进程 {proc.pid}，正在清理")
                proc.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        return False

    def start_game(self) -> bool:
        """启动游戏"""
        if self.check_game_alive():
            if self.last_check_time is None or time() - self.last_check_time > 60:
                self.last_check_time = time()
                self.check_in_short_time = 0
            else:
                self.check_in_short_time += 1
            if self.check_in_short_time > 5:
                from tasks.base.retry import kill_game

                kill_game()
                self.check_in_short_time = 0
            else:
                return True

        if IS_LINUX:
            return self._start_game_linux()

        if not os.path.exists(self.game_path):
            self.log.error(f"游戏路径不存在：{self.game_path}，使用steam命令启动...")
            self.game_path_exists = False

        try:
            webbrowser.open(self.game_url)
            self.log.info("使用steam命令启动游戏")
            sleep(5)
            if not self.check_game_alive() and self.game_path_exists:
                os.startfile(self.game_path)
                self.log.info(f"游戏启动：{self.game_path}")
            return True
        except Exception as e:
            self.log.error(f"启动游戏时发生错误：{e}")
        return False

    def _start_game_linux(self) -> bool:
        steam = shutil.which("steam")
        try:
            if steam:
                subprocess.Popen(
                    [steam, "-applaunch", "1973530"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                self.log.info("使用 Steam 启动 Limbus Company")
            else:
                webbrowser.open(self.game_url)
                self.log.info("使用 steam:// 链接启动 Limbus Company")
        except Exception as exc:
            self.log.error(f"启动游戏时发生错误：{exc}")
            return False
        sleep(5)
        if not self.check_game_alive():
            # A user-configured Linux wrapper (for example gamescope) is also
            # supported; only fall back to it when the Steam URL did nothing.
            path = os.path.expanduser(self.game_path or "")
            if path and os.path.isfile(path):
                try:
                    subprocess.Popen([path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                     start_new_session=True)
                    self.log.info(f"游戏启动：{path}")
                except Exception as exc:
                    self.log.error(f"通过配置路径启动游戏失败：{exc}")
            else:
                self.game_path_exists = False
        return True

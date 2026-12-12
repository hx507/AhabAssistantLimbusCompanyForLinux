"""
utils.schedule_helper: 计划任务的帮助类的实现
"""

import datetime
import getpass
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

from module.logger import log

if sys.platform == "win32":
    import winreg

    import win32com.client
    from pywintypes import com_error


class ScheduleHelper:
    """
    计划任务的帮助类
    """

    def __init__(self):
        if os.name == "nt":
            self._impl = ScheduleHelper_Win32()
        elif sys.platform.startswith("linux"):
            self._impl = ScheduleHelper_Linux()
        else:
            raise RuntimeError("未知平台")

    def register_daily_task(self, task_name: str, cmd_line: str, h: int, m: int):
        """注册每日任务"""
        if (h not in range(24)) or (m not in range(60)):
            raise ValueError("无效参数")
        self._impl.register_daily_task(task_name, cmd_line, h, m)

    def register_onstart_task(self, task_name: str, cmd_line: str):
        """注册启动任务"""
        self._impl.register_onstart_task(task_name, cmd_line)

    def unregister_task(self, task_name: str):
        """注销任务"""
        self._impl.unregister_task(task_name)
        log.info("移除每日任务成功")


class ScheduleHelper_Linux:
    """Schedule Helper on Linux: systemd user timers + XDG autostart."""

    def __init__(self):
        self.project_root = Path(__file__).resolve().parents[1]
        self.data_dir = Path.home() / ".local" / "share" / "AALC" / "tasks"
        self.unit_dir = Path.home() / ".config" / "systemd" / "user"
        self.autostart_dir = Path.home() / ".config" / "autostart"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.unit_dir.mkdir(parents=True, exist_ok=True)
        self.autostart_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _slug(task_name: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", task_name).strip("-").lower()
        return slug or "task"

    def _script_path(self, task_name: str) -> Path:
        return self.data_dir / f"{self._slug(task_name)}.sh"

    def _write_script(self, task_name: str, cmd_line: str) -> Path:
        script = self._script_path(task_name)
        if getattr(sys, "frozen", False):
            command = [sys.executable, *shlex.split(cmd_line)]
        else:
            command = [sys.executable, str(self.project_root / "main.py"), *shlex.split(cmd_line)]
        content = (
            "#!/bin/sh\n"
            f"cd {shlex.quote(str(self.project_root))}\n"
            f"exec {shlex.join(command)}\n"
        )
        script.write_text(content, encoding="utf-8")
        script.chmod(0o755)
        return script

    def _systemctl(self, *args: str) -> bool:
        try:
            result = subprocess.run(
                ["systemctl", "--user", *args],
                capture_output=True,
                text=True,
                check=False,
            )
        except FileNotFoundError:
            log.warning("未找到 systemctl，无法注册 Linux 计划任务")
            return False
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            log.warning(f"systemctl --user {' '.join(args)} 失败: {detail}")
            return False
        return True

    def _unit_name(self, task_name: str) -> str:
        return f"aalc-{self._slug(task_name)}"

    def register_daily_task(self, task_name: str, cmd_line: str, h: int, m: int):
        script = self._write_script(task_name, cmd_line)
        unit = self._unit_name(task_name)
        service = self.unit_dir / f"{unit}.service"
        timer = self.unit_dir / f"{unit}.timer"
        service.write_text(
            "[Unit]\n"
            f"Description=AALC Daily Task ({task_name})\n\n"
            "[Service]\n"
            "Type=oneshot\n"
            f"ExecStart=/bin/sh {script}\n",
            encoding="utf-8",
        )
        timer.write_text(
            "[Unit]\n"
            f"Description=AALC Daily Task ({task_name})\n\n"
            "[Timer]\n"
            f"OnCalendar=*-*-* {h:02d}:{m:02d}:00\n"
            "Persistent=true\n"
            f"Unit={unit}.service\n\n"
            "[Install]\n"
            "WantedBy=timers.target\n",
            encoding="utf-8",
        )
        if self._systemctl("daemon-reload") and self._systemctl("enable", "--now", f"{unit}.timer"):
            log.info(f"创建每日任务成功，执行时间为每日{h:02d}:{m:02d}")
        else:
            log.warning("systemd 计划任务注册失败，但 unit 文件已写入")

    def register_onstart_task(self, task_name: str, cmd_line: str):
        script = self._write_script(task_name, cmd_line)
        desktop = self.autostart_dir / f"{self._unit_name(task_name)}.desktop"
        desktop.write_text(
            "[Desktop Entry]\n"
            "Type=Application\n"
            f"Name={task_name}\n"
            f"Exec=/bin/sh {script}\n"
            "Terminal=false\n"
            "X-GNOME-Autostart-enabled=true\n",
            encoding="utf-8",
        )
        log.info(f"创建开机自启动项成功: {desktop}")

    def unregister_task(self, task_name: str):
        unit = self._unit_name(task_name)
        self._systemctl("disable", "--now", f"{unit}.timer")
        for path in (
            self.unit_dir / f"{unit}.service",
            self.unit_dir / f"{unit}.timer",
            self.autostart_dir / f"{unit}.desktop",
            self._script_path(task_name),
        ):
            try:
                path.unlink()
            except FileNotFoundError:
                pass
        self._systemctl("daemon-reload")


class ScheduleHelper_Win32:
    """
    Schedule Helper 在 Win32 平台的实现
    """

    def __init__(self):
        self.scheduler = win32com.client.Dispatch("Schedule.Service")
        self.scheduler.Connect()
        self.root = self.scheduler.GetFolder("\\")

    def register_daily_task(self, task_name: str, cmd_line: str, h: int, m: int):
        task_def = self.scheduler.NewTask(0)
        task_def.RegistrationInfo.Description = "AALC Daily Task"
        task_def.RegistrationInfo.Author = getpass.getuser()

        trigger = task_def.Triggers.Create(2)  # 每日触发器
        trigger.StartBoundary = datetime.datetime.now().replace(hour=h, minute=m, second=0, microsecond=0).isoformat()
        trigger.DaysInterval = 1
        trigger.Enabled = True

        action = task_def.Actions.Create(0)
        action.Path = sys.executable
        action.Arguments = cmd_line
        action.WorkingDirectory = os.path.dirname(sys.executable)

        task_def.Principal.RunLevel = 1  # 管理员权限运行
        task_def.Principal.LogonType = 3
        task_def.Principal.Id = task_name
        task_def.Settings.Enabled = True
        task_def.Settings.Hidden = False
        task_def.Settings.ExecutionTimeLimit = "PT0S"
        task_def.Settings.DisallowStartIfOnBatteries = False
        task_def.Settings.StopIfGoingOnBatteries = False

        try:
            self.root.RegisterTaskDefinition(task_name, task_def, 6, None, None, 3)
            log.info(f"创建每日任务成功，执行时间为每日{h:02d}:{m:02d}")
        except com_error as e:
            log.error(f"创建任务 {task_name} 失败")
            raise e

    def register_onstart_task(self, task_name: str, cmd_line: str):
        task_def = self.scheduler.NewTask(0)
        task_def.RegistrationInfo.Description = "AALC OnStart Task"
        task_def.RegistrationInfo.Author = getpass.getuser()

        trigger = task_def.Triggers.Create(9)  # 登录触发器
        trigger.Enabled = True

        action = task_def.Actions.Create(0)
        action.Path = sys.executable
        action.Arguments = cmd_line
        action.WorkingDirectory = os.path.dirname(sys.executable)

        task_def.Principal.RunLevel = 1  # 管理员权限运行
        task_def.Principal.LogonType = 3
        task_def.Principal.Id = task_name
        task_def.Settings.Enabled = True
        task_def.Settings.Hidden = False
        task_def.Settings.ExecutionTimeLimit = "PT0S"
        task_def.Settings.DisallowStartIfOnBatteries = False
        task_def.Settings.StopIfGoingOnBatteries = False

        try:
            self.root.RegisterTaskDefinition(task_name, task_def, 6, None, None, 3)
        except com_error as e:
            log.error(f"创建任务 {task_name} 失败")
            raise e

    def unregister_task(self, task_name: str):
        def unregister_onstart_task_registry(self, task_name):
            """
            删除自启动项
            """
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            try:
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
                winreg.DeleteValue(key, task_name)
                winreg.CloseKey(key)
                log.debug(f"已移除启动项: {task_name}")
            except FileNotFoundError:
                pass  # 已经不存在了
            except Exception as e:
                log.debug(f"通过移除注册表移除启动项失败: {e}")

        try:
            if task_name == "AALC Autostart":
                unregister_onstart_task_registry(self, task_name)
            self.root.DeleteTask(task_name, 0)
        except com_error as e:
            log.warning(f"尝试删除不存在的任务 {task_name}")
            raise e

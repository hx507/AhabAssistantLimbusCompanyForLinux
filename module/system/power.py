import ctypes
import subprocess
import threading

from module.after_completion_types import (
    POWER_ACTION_HIBERNATE,
    POWER_ACTION_LOCK,
    POWER_ACTION_NONE,
    POWER_ACTION_SHUTDOWN,
    POWER_ACTION_SLEEP,
)
from module.logger import log
from module.system.shell import run_command
from utils.os_flags import IS_LINUX, IS_WINDOWS

_ES_CONTINUOUS = 0x80000000
_ES_SYSTEM_REQUIRED = 0x00000001
_ES_DISPLAY_REQUIRED = 0x00000002
_keep_awake_lock = threading.Lock()
# SetThreadExecutionState 绑定调用线程，因此这里不能用单个全局 depth 表达状态。
_keep_awake_depths: dict[int, int] = {}
# Linux 使用 systemd-inhibit 子进程保持唤醒（不阻止用户操作）。
_linux_inhibit_lock = threading.Lock()
_linux_inhibit_process: subprocess.Popen | None = None


def supports_power_actions() -> bool:
    return IS_WINDOWS or IS_LINUX


def _set_thread_execution_state(state: int) -> None:
    result = ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint32(state))
    if result == 0:
        raise ctypes.WinError()


def _update_keep_awake_depth(delta: int) -> tuple[int, int]:
    # 启用与释放必须在同一线程配对，避免误清理其他线程的执行状态。
    thread_id = threading.get_ident()
    with _keep_awake_lock:
        previous_depth = _keep_awake_depths.get(thread_id, 0)
        current_depth = max(0, previous_depth + delta)
        if current_depth == 0:
            _keep_awake_depths.pop(thread_id, None)
        else:
            _keep_awake_depths[thread_id] = current_depth
        return previous_depth, current_depth


def apply_power_keep_awake(enable: bool) -> None:
    """
    使用 SetThreadExecutionState 阻止系统休眠和关闭显示器。
    状态绑定在调用线程上，线程结束时由 Windows 自动回收，无需手动 CloseHandle。
    这里按线程维护深度计数，避免跨线程共享全局状态导致错误释放。
    Linux 使用 systemd-inhibit 子进程防止空闲休眠。
    """
    if not IS_WINDOWS:
        if IS_LINUX:
            _apply_power_keep_awake_linux(enable)
        return

    try:
        if enable:
            previous_depth, _ = _update_keep_awake_depth(1)
            if previous_depth == 0:
                state = _ES_CONTINUOUS | _ES_SYSTEM_REQUIRED | _ES_DISPLAY_REQUIRED
                _set_thread_execution_state(state)
                log.info("已启用运行时防息屏和保持显示器常亮")
        else:
            previous_depth, current_depth = _update_keep_awake_depth(-1)
            if previous_depth > 0 and current_depth == 0:
                _set_thread_execution_state(_ES_CONTINUOUS)
                log.info("已恢复系统默认息屏策略")
    except Exception:
        log.exception("设置防息屏状态失败")


def _apply_power_keep_awake_linux(enable: bool) -> None:
    """Keep the session awake on Linux via systemd-inhibit."""
    global _linux_inhibit_process

    with _linux_inhibit_lock:
        if enable:
            if _linux_inhibit_process is not None:
                return
            command = [
                "systemd-inhibit",
                "--what=idle:sleep",
                "--who=AALC",
                "--why=Limbus Company automation is running",
                "--mode=block",
                "sleep",
                "infinity",
            ]
            try:
                _linux_inhibit_process = subprocess.Popen(
                    command,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                log.info("已启用 systemd 防休眠")
            except Exception:
                log.exception("启用 systemd 防休眠失败")
            return

        process = _linux_inhibit_process
        _linux_inhibit_process = None
        if process is not None and process.poll() is None:
            try:
                process.terminate()
                process.wait(timeout=3)
            except Exception:
                try:
                    process.kill()
                except Exception:
                    pass
            log.info("已恢复系统默认息屏策略")


def run_power_action(power_action: str) -> None:
    if power_action == POWER_ACTION_NONE:
        return
    if not supports_power_actions():
        log.info(f"跳过电源动作 {power_action}：当前系统暂不支持")
        return
    if IS_LINUX:
        commands = {
            POWER_ACTION_SLEEP: (["systemctl", "suspend"], "睡眠"),
            POWER_ACTION_HIBERNATE: (["systemctl", "hibernate"], "休眠"),
            POWER_ACTION_SHUTDOWN: (["systemctl", "poweroff"], "关机"),
            POWER_ACTION_LOCK: (["loginctl", "lock-session"], "锁屏"),
        }
        item = commands.get(power_action)
        if item is None:
            log.warning(f"未知电源动作: {power_action}")
            return
        command, label = item
        if run_command(command) == 0:
            log.info(f"已执行：{label}")
        return
    if power_action == POWER_ACTION_SLEEP:
        if run_command(["rundll32.exe", "powrprof.dll,SetSuspendState", "Sleep"]) == 0:
            log.info("已执行：睡眠")
        return
    if power_action == POWER_ACTION_HIBERNATE:
        if run_command(["rundll32.exe", "powrprof.dll,SetSuspendState", "Hibernate"]) == 0:
            log.info("已执行：休眠")
        return
    if power_action == POWER_ACTION_SHUTDOWN:
        if run_command(["shutdown", "/s", "/t", "30"]) == 0:
            log.info("已执行：关机（30 秒后）")
        return
    if power_action == POWER_ACTION_LOCK:
        if ctypes.windll.user32.LockWorkStation() == 0:
            log.warning("执行锁屏失败：LockWorkStation 返回 0")
        else:
            log.info("已执行：锁屏")
        return
    log.warning(f"未知电源动作: {power_action}")

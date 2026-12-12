"""Screenshot support for gamescope on KDE Wayland.

When the game runs inside gamescope, its XWayland window is presented through a
native Wayland surface owned by gamescope.  Reading the nested X11 window with
XGetImage returns black because Xwayland hands the client buffers directly to
gamescope.  KWin, however, can capture the gamescope surface through its
ScreenShot2 D-Bus API.  This module wraps that API and normalizes the result to
the game's client size so the rest of AALC sees the same 16:9 image it would
get from a normal X11 window.
"""

from __future__ import annotations

import asyncio
import os
import re
import threading

from PIL import Image, ImageStat

from module.logger import log

_UUID_RE = re.compile(r"\{[0-9a-fA-F-]{36}\}")


def _variant_value(value):
    return getattr(value, "value", value)


class KWinCapture:
    """Persistent D-Bus client for KWin's ScreenShot2 / WindowsRunner."""

    def __init__(self):
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="KWinCapture")
        self._bus = None
        self._ready = threading.Event()
        self._closed = False
        self._uuid_cache: dict[str, str] = {}
        self._thread.start()
        self._ready.wait(3)

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._ready.set()
        self._loop.run_forever()

    def _submit(self, coro, timeout: float = 10.0):
        future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return future.result(timeout)

    async def _get_bus(self):
        if self._bus is None:
            from dbus_next.aio import MessageBus

            self._bus = await MessageBus(negotiate_unix_fd=True).connect()
        return self._bus

    async def _reset_bus(self) -> None:
        if self._bus is not None:
            try:
                self._bus.disconnect()
            except Exception:
                pass
            self._bus = None

    # ------------------------------------------------------------- discovery
    async def _find_uuid_async(self, title: str) -> str | None:
        from dbus_next import Message

        bus = await self._get_bus()
        message = Message(
            destination="org.kde.KWin",
            path="/WindowsRunner",
            interface="org.kde.krunner1",
            member="Match",
            signature="s",
            body=[title],
        )
        reply = await bus.call(message)
        if reply is None or not reply.body:
            return None
        candidates = []
        for item in reply.body[0]:
            try:
                match_id = str(item[0])
                text = str(item[1])
            except Exception:
                continue
            found = _UUID_RE.search(match_id)
            if found:
                candidates.append((text, found.group(0)))
        for text, uuid in candidates:
            if text == title:
                return uuid
        if candidates:
            return candidates[0][1]
        return None

    def find_uuid(self, title: str) -> str | None:
        cached = self._uuid_cache.get(title)
        if cached:
            return cached
        try:
            uuid = self._submit(self._find_uuid_async(title))
        except Exception as exc:
            log.debug(f"KWin 窗口查找失败: {exc}")
            try:
                self._submit(self._reset_bus(), timeout=2)
            except Exception:
                pass
            return None
        if uuid:
            self._uuid_cache[title] = uuid
        return uuid

    # ---------------------------------------------------------------- capture
    async def _capture_async(self, uuid: str) -> tuple[Image.Image, dict] | None:
        from dbus_next import Message

        bus = await self._get_bus()
        read_fd, write_fd = os.pipe()
        chunks: list[bytes] = []

        def reader() -> None:
            while True:
                try:
                    data = os.read(read_fd, 1 << 16)
                except OSError:
                    break
                if not data:
                    break
                chunks.append(data)

        reader_thread = threading.Thread(target=reader, daemon=True)
        reader_thread.start()
        message = Message(
            destination="org.kde.KWin",
            path="/org/kde/KWin/ScreenShot2",
            interface="org.kde.KWin.ScreenShot2",
            member="CaptureWindow",
            signature="sa{sv}h",
            body=[uuid, {}, 0],
            unix_fds=[write_fd],
        )
        try:
            try:
                reply = await bus.call(message)
            except Exception:
                await self._reset_bus()
                raise
        finally:
            try:
                os.close(write_fd)
            except OSError:
                pass
        reader_thread.join(timeout=10)
        try:
            os.close(read_fd)
        except OSError:
            pass
        if reply is None or reply.message_type.name != "METHOD_RETURN":
            error = getattr(reply, "error_name", None)
            log.debug(f"KWin 截图失败: {error}")
            self._uuid_cache.clear()
            await self._reset_bus()
            return None
        if not reply.body:
            return None
        raw = b"".join(chunks)
        meta = reply.body[0]
        meta = {key: _variant_value(value) for key, value in meta.items()}
        width = int(meta.get("width", 0))
        height = int(meta.get("height", 0))
        stride = int(meta.get("stride", 0))
        if width <= 0 or height <= 0 or not raw:
            return None
        bpp = max(1, stride // width)
        mode = "RGBX" if bpp == 4 else "RGB"
        try:
            image = Image.frombuffer("RGB", (width, height), raw, "raw", mode, stride, 1)
            image = image.convert("RGB")
        except Exception as exc:
            log.debug(f"KWin 截图解码失败: {exc}")
            return None
        return image, meta

    def capture(self, title: str) -> Image.Image | None:
        uuid = self.find_uuid(title)
        if not uuid:
            log.debug("未找到 gamescope 窗口，无法使用 KWin 截图")
            return None
        try:
            result = self._submit(self._capture_async(uuid), timeout=15)
        except Exception as exc:
            log.debug(f"KWin 截图调用失败: {exc}")
            self._uuid_cache.clear()
            return None
        if result is None:
            return None
        return result[0]

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self._submit(self._reset_bus(), timeout=2)
        except Exception:
            pass
        try:
            self._loop.call_soon_threadsafe(self._loop.stop)
        except Exception:
            pass


def _is_black_strip(image: Image.Image) -> bool:
    gray = image.convert("L")
    stat = ImageStat.Stat(gray)
    return stat.mean[0] < 6 and stat.stddev[0] < 4


def normalize_capture(image: Image.Image, target_width: int, target_height: int) -> Image.Image:
    """Crop letterbox bars (if any) and resize to the game's client size."""
    if target_width <= 0 or target_height <= 0:
        return image
    if image.size == (target_width, target_height):
        return image
    width, height = image.size
    target_aspect = target_width / target_height
    source_aspect = width / height
    if abs(source_aspect - target_aspect) > 0.02:
        if source_aspect > target_aspect:
            content_width = max(1, int(round(height * target_aspect)))
            left = (width - content_width) // 2
            edge = max(1, left // 2)
            if _is_black_strip(image.crop((0, 0, edge, height))) and _is_black_strip(
                image.crop((width - edge, 0, width, height))
            ):
                image = image.crop((left, 0, left + content_width, height))
        else:
            content_height = max(1, int(round(width / target_aspect)))
            top = (height - content_height) // 2
            edge = max(1, top // 2)
            if _is_black_strip(image.crop((0, 0, width, edge))) and _is_black_strip(
                image.crop((0, height - edge, width, height))
            ):
                image = image.crop((0, top, width, top + content_height))
    if image.size != (target_width, target_height):
        image = image.resize((target_width, target_height), Image.Resampling.LANCZOS)
    return image

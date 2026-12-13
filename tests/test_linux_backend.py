import sys

import pytest
from PIL import Image, ImageDraw

from module.game_and_screen.kwin_capture import normalize_capture

if sys.platform == "linux":
    from module.game_and_screen.linux_x11 import keysym_for_key
else:
    keysym_for_key = None

linux_only = pytest.mark.skipif(sys.platform != "linux", reason="Linux X11 backend")


def _center_panel(width: int, height: int) -> Image.Image:
    image = Image.new("RGB", (width, height), (0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rectangle((width // 4, height // 4, width * 3 // 4, height * 3 // 4), fill=(200, 40, 40))
    return image


@linux_only
def test_keysym_mapping_covers_task_keys():
    for key in ("esc", "enter", "space", "p", "up", "down", "left", "right"):
        assert keysym_for_key(key) is not None
    assert keysym_for_key("not-a-key") is None


def test_normalize_capture_resizes_to_game_client_size():
    source = _center_panel(1280, 720)
    result = normalize_capture(source, 1920, 1080)
    assert result.size == (1920, 1080)


def test_normalize_capture_keeps_matching_size():
    source = _center_panel(1920, 1080)
    result = normalize_capture(source, 1920, 1080)
    assert result.size == (1920, 1080)
    assert result is source


def test_normalize_capture_crops_letterbox_bars():
    # 1000x1000 canvas with a 16:9 800x450 content area in the middle.
    source = Image.new("RGB", (1000, 1000), (0, 0, 0))
    panel = _center_panel(800, 450)
    source.paste(panel, (100, 275))
    result = normalize_capture(source, 1600, 900)
    assert result.size == (1600, 900)
    # The red panel should still cover the central area after cropping.
    r, g, b = result.getpixel((800, 450))
    assert r > 100 and g < 100


def test_game_process_matching_excludes_steam_launchers():
    from utils.process_utils import game_process_matches

    assert game_process_matches(
        None,
        "LimbusCompany.exe",
        {"name": "LimbusCompany.e", "cmdline": ["S:\\LimbusCompany.exe"]},
    )
    assert game_process_matches(
        None,
        "LimbusCompany.exe",
        {"name": "LimbusCompany.exe", "cmdline": ["C:\\LimbusCompany.exe"]},
    )
    # The launcher has the game path in argv but is not the game itself.
    assert not game_process_matches(
        None,
        "LimbusCompany.exe",
        {
            "name": "steam-runtime-launch-client",
            "cmdline": ["steam-runtime-launch-client", "/tmp/LimbusCompany.exe"],
        },
    )
    # The AALC directory is named AhabAssistantLimbusCompany...; its Python
    # executable path must not make AALC look like the game.
    assert not game_process_matches(
        None,
        "LimbusCompany.exe",
        {
            "name": "python",
            "cmdline": [
                "/home/d0048/Desktop/LimbusAutomation/AhabAssistantLimbusCompanyForLinux/.venv/bin/python",
                "main.py",
            ],
        },
    )
    # Wine exposes the game as a backslash path, possibly with spaces.
    assert game_process_matches(
        None,
        "LimbusCompany.exe",
        {
            "name": "wine64-preloader",
            "cmdline": ["S:\\steamapps\\common\\Limbus Company\\LimbusCompany.exe"],
        },
    )


def test_game_process_matching_excludes_current_process() -> None:
    import os

    from utils.process_utils import game_process_matches

    class CurrentProcess:
        pid = os.getpid()

    assert not game_process_matches(
        CurrentProcess(),
        "LimbusCompany.exe",
        {"name": "LimbusCompany.exe", "cmdline": ["S:\\LimbusCompany.exe"]},
    )

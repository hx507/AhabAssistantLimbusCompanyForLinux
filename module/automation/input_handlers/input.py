import sys

from . import AbstractInput

if sys.platform == "win32":
    from .input_windows import BackgroundInput, Input, WindowMoveInput
else:
    from .input_linux import BackgroundInput, Input, WindowMoveInput

__all__ = ["AbstractInput", "BackgroundInput", "Input", "WindowMoveInput"]

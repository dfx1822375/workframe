import os
import sys
from typing import Tuple


DEFAULT_CONSOLE_VIEWPORT = (100, 28)


def prepare_console() -> None:
    if os.name != "nt":
        return

    _enable_windows_virtual_terminal()
    _set_windows_code_page()
    _reconfigure_standard_streams()


def _enable_windows_virtual_terminal() -> None:
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return
        kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass


def configure_console_viewport(width: int, height: int) -> Tuple[int, int]:
    if os.name != "nt":
        return width, height

    safe_width = max(60, min(width, 180))
    safe_height = max(20, min(height, 60))
    if _set_console_viewport(safe_width, safe_height):
        return safe_width, safe_height

    fallback_width, fallback_height = DEFAULT_CONSOLE_VIEWPORT
    if (safe_width, safe_height) != DEFAULT_CONSOLE_VIEWPORT:
        _set_console_viewport(fallback_width, fallback_height)
    return DEFAULT_CONSOLE_VIEWPORT


def _set_console_viewport(width: int, height: int) -> bool:
    try:
        result = os.system("mode con: cols={0} lines={1}".format(width, height))
    except Exception:
        return False
    return result == 0


def _set_windows_code_page() -> None:
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleOutputCP(65001)
        kernel32.SetConsoleCP(65001)
    except Exception:
        pass


def _reconfigure_standard_streams() -> None:
    for stream_name in ("stdout", "stderr", "stdin"):
        stream = getattr(sys, stream_name, None)
        if stream is None:
            continue
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                if stream_name == "stdin":
                    reconfigure(encoding="utf-8")
                else:
                    reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass

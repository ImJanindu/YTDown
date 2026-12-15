"""Native Windows desktop launcher for YTDown (PyWebView Edge WebView2 + embedded FastAPI)."""

from __future__ import annotations

import ctypes
import os
import socket
import sys
import threading
import time
from pathlib import Path

# Mark desktop runtime mode before importing backend modules
os.environ["YTDOWN_DESKTOP"] = "1"


def _setup_sys_path() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        bundle_root = Path(getattr(sys, "_MEIPASS")).resolve()
        backend_path = bundle_root / "backend"
    else:
        bundle_root = Path(__file__).resolve().parent.parent
        backend_path = bundle_root / "backend"

    if str(backend_path) not in sys.path:
        sys.path.insert(0, str(backend_path))
    return bundle_root


BUNDLE_ROOT = _setup_sys_path()

import uvicorn  # noqa: E402
import webview  # noqa: E402

from app.config import APP_NAME, USER_DATA_DIR, initialize_user_config, logger  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402
from app.services.dialogs import register_desktop_dialog_handlers  # noqa: E402

DEFAULT_WINDOW_WIDTH = 1040
DEFAULT_WINDOW_HEIGHT = 780
MIN_WINDOW_WIDTH = 760
MIN_WINDOW_HEIGHT = 620


def _set_windows_app_id() -> None:
    """Assign an explicit Windows AppUserModelID so the taskbar uses YTDown's icon."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ImJanindu.YTDown.Desktop.1")
    except Exception:
        pass


def _enable_windows_dark_titlebar(window: webview.Window) -> None:
    """Apply Windows 10/11 immersive dark titlebar attribute to match YTDown's dark glass theme."""
    if sys.platform != "win32":
        return
    try:
        hwnd = None
        native = getattr(window, "native", None)
        if native is not None and hasattr(native, "Handle"):
            hwnd = native.Handle.ToInt32()
        if not hwnd:
            hwnd = ctypes.windll.user32.FindWindowW(None, APP_NAME)
        if not hwnd:
            return
        value = ctypes.c_int(1)
        # 20 = DWMWA_USE_IMMERSIVE_DARK_MODE (Win 10 2004+ & Win 11), 19 = older Win 10 builds
        for attr in (20, 19):
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd,
                attr,
                ctypes.byref(value),
                ctypes.sizeof(value),
            )
    except Exception:
        pass


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        sock.listen(1)
        return int(sock.getsockname()[1])


def _wait_for_server(port: int, timeout_seconds: float = 12.0) -> bool:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.25)
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.05)
    return False


def _resolve_icon_path() -> str | None:
    candidate = BUNDLE_ROOT / "desktop" / "assets" / "ytdown.ico"
    return str(candidate) if candidate.is_file() else None


def main() -> None:
    _set_windows_app_id()
    initialize_user_config()

    port = _find_free_port()
    base_url = f"http://127.0.0.1:{port}"

    # log_config=None prevents Uvicorn from failing when sys.stderr is None in --windowed .exe builds
    uvicorn_config = uvicorn.Config(
        app=fastapi_app,
        host="127.0.0.1",
        port=port,
        log_config=None,
        access_log=False,
    )
    server = uvicorn.Server(uvicorn_config)

    server_thread = threading.Thread(
        target=server.run,
        name="ytdown-fastapi-server",
        daemon=True,
    )
    server_thread.start()

    if not _wait_for_server(port):
        logger.error("Local YTDown backend failed to start on port %s", port)
        sys.exit(1)

    logger.info("YTDown desktop server listening on %s", base_url)

    webview.settings["ALLOW_DOWNLOADS"] = True
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True

    # Leave x=None, y=None so Windows natively centers the window on the screen every launch
    window = webview.create_window(
        title=APP_NAME,
        url=base_url,
        width=DEFAULT_WINDOW_WIDTH,
        height=DEFAULT_WINDOW_HEIGHT,
        min_size=(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT),
        resizable=True,
        background_color="#080a11",
        text_select=True,
    )

    if window is None:
        server.should_exit = True
        sys.exit(1)

    def _pick_folder(initial_dir: str | None) -> str | None:
        start = initial_dir if (initial_dir and Path(initial_dir).is_dir()) else str(Path.home())
        result = window.create_file_dialog(webview.FileDialog.FOLDER, directory=start)
        if result and len(result) > 0:
            return str(Path(result[0]).resolve())
        return None

    def _pick_cookies(initial_file: str | None) -> str | None:
        start_dir = str(Path.home())
        if initial_file:
            p = Path(initial_file)
            if p.parent.is_dir():
                start_dir = str(p.parent)
        result = window.create_file_dialog(
            webview.FileDialog.OPEN,
            directory=start_dir,
            allow_multiple=False,
            file_types=("Cookie text files (*.txt)", "All files (*.*)"),
        )
        if result and len(result) > 0:
            return str(Path(result[0]).resolve())
        return None

    register_desktop_dialog_handlers(_pick_folder, _pick_cookies)

    window.events.shown += lambda: _enable_windows_dark_titlebar(window)

    cache_dir = USER_DATA_DIR / "webview_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    icon_path = _resolve_icon_path()

    try:
        webview.start(
            gui="edgechromium",
            private_mode=False,
            storage_path=str(cache_dir),
            icon=icon_path,
            debug=False,
        )
    finally:
        logger.info("Shutting down YTDown desktop backend...")
        server.should_exit = True
        server_thread.join(timeout=3.0)


if __name__ == "__main__":
    main()

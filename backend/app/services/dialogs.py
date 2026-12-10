"""Native Windows Explorer file and folder picker dialog bridge."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Callable

from app.config import logger

DialogHandler = Callable[[str | None], str | None]

_desktop_folder_handler: DialogHandler | None = None
_desktop_file_handler: DialogHandler | None = None


def register_desktop_dialog_handlers(
    folder_handler: DialogHandler,
    file_handler: DialogHandler,
) -> None:
    """Register native pywebview window dialog handlers when running in desktop mode."""
    global _desktop_folder_handler, _desktop_file_handler
    _desktop_folder_handler = folder_handler
    _desktop_file_handler = file_handler


def _tk_pick_folder(initial_dir: str | None) -> str | None:
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        start = initial_dir if (initial_dir and Path(initial_dir).is_dir()) else str(Path.home())
        selected = filedialog.askdirectory(
            parent=root,
            title="Select YTDown Download Folder",
            initialdir=start,
            mustexist=False,
        )
        return str(Path(selected).resolve()) if selected else None
    finally:
        root.destroy()


def _tk_pick_cookies_file(initial_file: str | None) -> str | None:
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        start_dir = str(Path.home())
        if initial_file:
            p = Path(initial_file)
            if p.parent.is_dir():
                start_dir = str(p.parent)
        selected = filedialog.askopenfilename(
            parent=root,
            title="Select YouTube Cookies File (cookies.txt)",
            initialdir=start_dir,
            filetypes=[
                ("Cookie text files", "*.txt"),
                ("All files", "*.*"),
            ],
        )
        return str(Path(selected).resolve()) if selected else None
    finally:
        root.destroy()


async def pick_download_folder(initial_dir: str | None = None) -> str | None:
    """Open a native OS folder selection dialog and return the chosen folder path."""
    handler = _desktop_folder_handler or _tk_pick_folder
    try:
        return await asyncio.to_thread(handler, initial_dir)
    except Exception as exc:
        logger.error("Folder picker dialog failed: %s", exc, exc_info=exc)
        raise RuntimeError("Could not open the folder selector dialog.") from exc


async def pick_cookies_file(initial_file: str | None = None) -> str | None:
    """Open a native OS file selection dialog for cookies.txt and return the chosen file path."""
    handler = _desktop_file_handler or _tk_pick_cookies_file
    try:
        return await asyncio.to_thread(handler, initial_file)
    except Exception as exc:
        logger.error("Cookies file picker dialog failed: %s", exc, exc_info=exc)
        raise RuntimeError("Could not open the file selector dialog.") from exc


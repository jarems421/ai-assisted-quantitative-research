"""Always-on Windows desktop launcher for Forgehall.

This module turns the local workstation into a desktop app. It starts the same
loopback engine, installs a desktop shortcut with the Forgehall icon, and installs
a login shortcut so the engine stays active. Installed Windows builds use a standalone WebView2 window.
Source-only checkouts retain the browser fallback.

No provider, credential, market feed or order route is added.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import webbrowser
from datetime import datetime, timezone
from pathlib import Path

from . import DEFAULT_PORT, VERSION
from .server import make_server
from .store import Store

REPO_ROOT = Path(__file__).resolve().parents[3]
NATIVE = REPO_ROOT / ".research" / "desktop" / "ForgeHall.exe"
ICON = REPO_ROOT / "src" / "research" / "workstation" / "web" / "forgehall.ico"
LOG = REPO_ROOT / ".research" / "workstation" / "desktop.log"
URL = f"http://127.0.0.1:{DEFAULT_PORT}/"
HEALTH = f"{URL}api/health"
MODULE = "src.research.workstation.desktop"
DESKTOP_NAME = "FORGEHALL.lnk"
LOGIN_NAME = "FORGEHALL (background).lnk"
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _log(message):
    """Write one line to the ignored desktop log. Never raise."""
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        if LOG.is_file() and LOG.stat().st_size > 256 * 1024:
            LOG.replace(LOG.with_suffix(".log.1"))
        with LOG.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(f"{_now()} {message}\n")
    except OSError:
        pass


def _say(message):
    """Print when a console exists, and always keep a log line."""
    _log(message)
    if sys.stdout is not None:
        try:
            print(message, flush=True)
        except (OSError, AttributeError):
            pass


def healthy(timeout=1.2, url=None):
    """True only for this Forgehall version on this loopback port."""
    try:
        with _OPENER.open(url or HEALTH, timeout=timeout) as response:
            if response.status != 200:
                return False
            value = json.loads(response.read(4096))
    except (OSError, ValueError):
        return False
    return isinstance(value, dict) and value.get("status") == "OK" and value.get("version") == VERSION


def _wait_healthy(seconds=8.0):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if healthy(timeout=0.6):
            return True
        time.sleep(0.2)
    return False


def _make_engine():
    return make_server(Store(repo=REPO_ROOT), port=DEFAULT_PORT)


def _serve(server):
    try:
        server.serve_forever(poll_interval=0.4)
    finally:
        server.server_close()


def edge_paths():
    """The common Edge locations, in the order Windows installs them."""
    roots = (
        os.environ.get("PROGRAMFILES(X86)"),
        os.environ.get("PROGRAMFILES"),
        os.environ.get("LOCALAPPDATA"),
    )
    return tuple(
        Path(root) / "Microsoft" / "Edge" / "Application" / "msedge.exe"
        for root in roots if root
    )


def app_command():
    for candidate in edge_paths():
        if candidate.is_file():
            return [str(candidate), f"--app={URL}", "--start-maximized"]
    return None


def _hall_windows():
    """Find visible Edge app windows with the workstation's exact title suffix."""
    if os.name != "nt":
        return set()
    from ctypes import wintypes

    user = ctypes.windll.user32
    windows = set()
    title = ctypes.create_unicode_buffer(256)
    kind = ctypes.create_unicode_buffer(64)

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def collect(handle, _):
        hwnd = wintypes.HWND(handle)
        if user.IsWindowVisible(hwnd):
            user.GetClassNameW(hwnd, kind, len(kind))
            if kind.value == "Chrome_WidgetWin_1":
                user.GetWindowTextW(hwnd, title, len(title))
                if title.value.endswith(" \u00b7 FORGEHALL"):
                    windows.add(handle)
        return True

    user.EnumWindows(collect, 0)
    return windows


def _maximize_new_window(previous):
    # A running Edge process can restore its saved bounds despite --start-maximized.
    if os.name != "nt":
        return
    for _ in range(50):
        opened = _hall_windows() - previous
        if opened:
            ctypes.windll.user32.ShowWindowAsync(ctypes.c_void_p(next(iter(opened))), 3)
            return
        time.sleep(0.1)


def open_app():
    """Open a standalone app window. Return True for a dedicated window."""
    if NATIVE.is_file():
        subprocess.Popen([str(NATIVE)], cwd=REPO_ROOT)
        return True
    command = app_command()
    if command:
        try:
            previous = _hall_windows()
            subprocess.Popen(command, cwd=str(REPO_ROOT),
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, close_fds=True)
            _maximize_new_window(previous)
            _log("app window: Edge")
            return True
        except OSError as error:
            _log(f"app window failed: {error}; browser fallback")
    try:
        webbrowser.open(URL)
        _log("app window: default browser")
    except Exception as error:  # browser launch is optional, never fatal
        _log(f"browser fallback failed: {error}")
    return False


def _alert(text):
    if os.name != "nt":
        return
    try:
        ctypes.windll.user32.MessageBoxW(0, text, "FORGEHALL", 0x10)
    except Exception:
        pass


def _pythonw():
    candidate = Path(sys.executable).with_name("pythonw.exe")
    return candidate if candidate.is_file() else Path(sys.executable)


def _ps_string(value):
    return "'" + str(value).replace("'", "''") + "'"


def _run_powershell(script, timeout=40):
    handle, name = tempfile.mkstemp(prefix="forgehall-", suffix=".ps1")
    os.close(handle)
    script_path = Path(name)
    script_path.write_text(script, encoding="utf-8", newline="\r\n")
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-File", str(script_path)],
            capture_output=True, text=True, timeout=timeout,
        )
    finally:
        script_path.unlink(missing_ok=True)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or "PowerShell failed").strip()[:400])
    return result.stdout.strip()


def install_shortcuts():
    """Create or refresh the desktop and login shortcuts. Return their paths."""
    if os.name != "nt":
        raise RuntimeError("DESKTOP_SHORTCUTS_WINDOWS_ONLY")
    if not ICON.is_file():
        raise RuntimeError(f"ICON_MISSING: {ICON}")
    target = _pythonw()
    if not target.is_file():
        raise RuntimeError(f"PYTHONW_MISSING: {target}")
    script = f"""
$ErrorActionPreference = "Stop"
$ws = New-Object -ComObject WScript.Shell
$desktopPath = Join-Path ([Environment]::GetFolderPath('Desktop')) {_ps_string(DESKTOP_NAME)}
$loginPath = Join-Path ([Environment]::GetFolderPath('Startup')) {_ps_string(LOGIN_NAME)}
function New-HallShortcut($path, $arguments, $description) {{
  $shortcut = $ws.CreateShortcut($path)
  $shortcut.TargetPath = {_ps_string(target)}
  if ($path -eq $desktopPath -and (Test-Path -LiteralPath {_ps_string(NATIVE)})) {{
    $shortcut.TargetPath = {_ps_string(NATIVE)}
    $arguments = ''
  }}
  $shortcut.Arguments = $arguments
  $shortcut.WorkingDirectory = {_ps_string(REPO_ROOT)}
  $shortcut.IconLocation = $shortcut.TargetPath
  if ($shortcut.TargetPath -eq {_ps_string(target)}) {{ $shortcut.IconLocation = {_ps_string(ICON)} + ',0' }}
  $shortcut.Description = $description
  $shortcut.WindowStyle = if ($path -eq $desktopPath) {{ 3 }} else {{ 7 }}
  $shortcut.Save()
}}
New-HallShortcut $desktopPath {_ps_string(f"-m {MODULE} --open")} 'FORGEHALL - local research forge'
New-HallShortcut $loginPath {_ps_string(f"-m {MODULE} --serve")} 'FORGEHALL - keep the local engine active'
[ordered]@{{desktop=$desktopPath; login=$loginPath; target={_ps_string(target)}; icon={_ps_string(ICON)}}} | ConvertTo-Json -Compress
"""
    raw = _run_powershell(script)
    try:
        value = json.loads(raw.splitlines()[-1])
    except (ValueError, IndexError) as error:
        raise RuntimeError(f"SHORTCUT_REPLY: {raw[:200]}") from error
    for key in ("desktop", "login"):
        if not Path(value.get(key, "")).is_file():
            raise RuntimeError(f"SHORTCUT_MISSING: {value.get(key)}")
    _log(f"shortcuts installed: {value['desktop']} | {value['login']}")
    return value


def remove_shortcuts():
    """Remove only the two shortcuts this launcher owns."""
    if os.name != "nt":
        raise RuntimeError("DESKTOP_SHORTCUTS_WINDOWS_ONLY")
    script = f"""
$ErrorActionPreference = "SilentlyContinue"
$desktopPath = Join-Path ([Environment]::GetFolderPath('Desktop')) {_ps_string(DESKTOP_NAME)}
$loginPath = Join-Path ([Environment]::GetFolderPath('Startup')) {_ps_string(LOGIN_NAME)}
Remove-Item -LiteralPath $desktopPath -Force
Remove-Item -LiteralPath $loginPath -Force
[ordered]@{{desktop=$desktopPath; login=$loginPath}} | ConvertTo-Json -Compress
"""
    raw = _run_powershell(script)
    try:
        value = json.loads(raw.splitlines()[-1])
    except (ValueError, IndexError) as error:
        raise RuntimeError(f"SHORTCUT_REPLY: {raw[:200]}") from error
    for key in ("desktop", "login"):
        if Path(value.get(key, "")).exists():
            raise RuntimeError(f"SHORTCUT_NOT_REMOVED: {value.get(key)}")
    _log(f"shortcuts removed: {raw}")
    return value


def _start_background_engine():
    """Start the hidden engine for --install. Return True when it started here."""
    if healthy():
        return False
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen(
        [str(_pythonw()), "-m", MODULE, "--serve"],
        cwd=str(REPO_ROOT), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, close_fds=True, creationflags=flags,
    )
    if not _wait_healthy(10):
        raise RuntimeError("ENGINE_DID_NOT_START: see .research/workstation/desktop.log")
    _log("background engine started")
    return True


def run_open():
    """Open the app, starting the hidden engine only when needed."""
    if healthy():
        open_app()
        return 0
    try:
        server = _make_engine()
    except OSError as error:
        _log(f"open failed: {error}")
        _alert(f"Forgehall could not use port {DEFAULT_PORT}.\n\n{error}\n\nSee:\n{LOG}")
        return 1
    thread = threading.Thread(target=_serve, args=(server,), name="forgehall-engine", daemon=True)
    thread.start()
    if not _wait_healthy(10):
        _log("open failed: engine health timeout")
        _alert(f"Forgehall started but did not answer on {URL}.\n\nSee:\n{LOG}")
        return 1
    open_app()
    _log("engine active (desktop open)")
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()
    return 0


def run_serve():
    """Keep the engine active without opening a window."""
    if healthy():
        _log("background engine already active")
        return 0
    try:
        server = _make_engine()
    except OSError as error:
        _log(f"serve failed: {error}")
        return 1
    _log(f"background engine listening: {URL}")
    try:
        _serve(server)
    except KeyboardInterrupt:
        pass
    return 0


def run_install():
    try:
        if not ICON.is_file():
            raise RuntimeError(f"ICON_MISSING: {ICON}")
        if not _pythonw().is_file():
            raise RuntimeError(f"PYTHONW_MISSING: {_pythonw()}")
        started = _start_background_engine()
        paths = install_shortcuts()
    except Exception as error:
        _log(f"install failed: {error}")
        _alert(f"Forgehall install failed.\n\n{error}\n\nSee:\n{LOG}")
        return 1
    _say(f"FORGEHALL engine: {'STARTED' if started else 'ALREADY ACTIVE'} at {URL}")
    _say(f"Desktop shortcut: {paths['desktop']}")
    _say(f"Login shortcut:   {paths['login']}")
    _say("Double-click FORGEHALL on the desktop. The engine stays active in the background.")
    return 0


def run_uninstall():
    try:
        paths = remove_shortcuts()
    except Exception as error:
        _log(f"uninstall failed: {error}")
        _alert(f"Forgehall uninstall failed.\n\n{error}")
        return 1
    _say(f"Removed: {paths['desktop']}")
    _say(f"Removed: {paths['login']}")
    _say("The running engine was not stopped. End its Python process to close it now.")
    return 0


def run_status():
    active = healthy()
    state = "ACTIVE" if active else "OFF"
    _say(f"FORGEHALL engine: {state} at {URL}")
    if sys.stdout is not None:
        if NATIVE.is_file():
            print("App window: ForgeHall.exe")
            return 0 if active else 1
        print(f"App window: {'Edge app mode' if app_command() else 'default browser'}")
    return 0 if active else 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="forgehall-desktop",
        description="Always-on desktop launcher for the local Forgehall workstation.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--open", action="store_true",
                       help="open the app, starting the engine if needed (default)")
    group.add_argument("--ensure", action="store_true", help="start or verify the local engine")
    group.add_argument("--serve", action="store_true",
                       help="keep the engine active without a window")
    group.add_argument("--install", action="store_true",
                       help="create the desktop and login shortcuts, then start the engine")
    group.add_argument("--uninstall", action="store_true",
                       help="remove the desktop and login shortcuts")
    group.add_argument("--status", action="store_true", help="show engine and window state")
    args = parser.parse_args(argv)
    if args.ensure:
        _start_background_engine()
        return 0
    if args.serve:
        return run_serve()
    if args.install:
        return run_install()
    if args.uninstall:
        return run_uninstall()
    if args.status:
        return run_status()
    return run_open()


if __name__ == "__main__":
    sys.exit(main())

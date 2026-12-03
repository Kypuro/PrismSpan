import ctypes as C
import logging
import multiprocessing as mp
import os
import subprocess
import sys
import threading
from datetime import date
from logging.handlers import RotatingFileHandler
from pathlib import Path

from .server import App, start_server
from .topology import enable_physical_pixels


def native_window(url, pipe):
    """Isolate WinForms so an unavailable or hung CLR cannot take down the tray."""
    try:
        enable_physical_pixels()
        import webview
        from webview.platforms import winforms
        quitting = threading.Event()
        webview.settings["ALLOW_FILE_URLS"] = False
        window = webview.create_window("PrismSpan", url, width=1240, height=860,
            min_size=(720, 520), background_color="#0B0D12", text_select=False)

        def closing():
            if not quitting.is_set():
                window.hide()
                return False

        def commands():
            window.events.loaded.wait()
            pipe.send(winforms.renderer)
            try:
                while pipe.recv() == "show":
                    window.show()
                    window.restore()
            except EOFError:
                pass
            quitting.set()
            window.destroy()

        window.events.closing += closing
        webview.start(commands, gui="edgechromium")
    except Exception as exc:
        try:
            pipe.send(str(exc))
        except (BrokenPipeError, EOFError):
            pass
    finally:
        pipe.close()


class Host:
    def __init__(self, url, root):
        self.url, self.root = url, root
        self.process = self.pipe = self.edge = None
        # In PyInstaller --onefile mode, spawning a second self-extracting mp.Process
        # adds a 20s unpack delay; use instant Edge --app native window directly.
        self.fallback = bool(getattr(sys, "frozen", False))
        self.lock = threading.Lock()
        self.closed = False

    def show(self):
        with self.lock:
            if self.closed:
                return
            if not self.fallback:
                if self.process and self.process.is_alive():
                    self.pipe.send("show")
                    return
                self.pipe, child = mp.Pipe()
                self.process = mp.Process(target=native_window, args=(self.url, child), daemon=True)
                self.process.start()
                child.close()
                try:
                    result = self.pipe.recv() if self.pipe.poll(20) else "startup timeout"
                except EOFError:
                    result = "host exited before first paint"
                if result == "edgechromium":
                    logging.info("Window host: pywebview / Edge WebView2")
                    return
                logging.warning("Native host unavailable: %s; trying Edge app mode", result)
                self._stop_native()
                self.fallback = True
            edge = next((p for base in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")
                         if (p := Path(os.environ.get(base, "")) / "Microsoft/Edge/Application/msedge.exe").is_file()), None)
            if not edge:
                raise RuntimeError("未找到 WebView2 或 Microsoft Edge")
            if self.edge and self.edge.poll() is None and self._edge_window(show=True):
                return
            self.edge = subprocess.Popen([str(edge), "--app=" + self.url,
                "--user-data-dir=" + str(self.root / "edge-profile"), "--no-first-run",
                "--disable-background-mode", "--no-default-browser-check"])
            logging.info("Window host: Microsoft Edge --app")

    def _edge_window(self, show):
        from ctypes import wintypes as W
        found = []

        @C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
        def visit(hwnd, _):
            pid = W.DWORD()
            C.windll.user32.GetWindowThreadProcessId(W.HWND(hwnd), C.byref(pid))
            if pid.value == self.edge.pid and C.windll.user32.IsWindowVisible(W.HWND(hwnd)):
                found.append(W.HWND(hwnd))
            return True
        C.windll.user32.EnumWindows(visit, 0)
        for hwnd in found:
            if show:
                C.windll.user32.ShowWindow(hwnd, 9)
                C.windll.user32.SetForegroundWindow(hwnd)
            else:
                C.windll.user32.PostMessageW(hwnd, 0x10, 0, 0)
        return bool(found)

    def _stop_native(self):
        if self.process:
            if self.process.is_alive():
                try:
                    self.pipe.send("quit")
                except (BrokenPipeError, EOFError):
                    pass
                self.process.join(2)
            if self.process.is_alive():
                self.process.terminate()
            self.process.join()
            self.pipe.close()
            self.process = None

    def close(self):
        with self.lock:
            self.closed = True
            self._stop_native()
            if self.edge and self.edge.poll() is None:
                self._edge_window(show=False)


def rotation_check(app):
    settings = app.settings()
    today = date.today().isoformat()
    if settings["rotate"] and settings["last_rotation"] != today:
        app.rotate(settings["source"])
        with app.store.edit() as s:
            s["settings"]["last_rotation"] = today


def main():
    enable_physical_pixels()
    kernel = C.WinDLL("kernel32", use_last_error=True)
    kernel.CreateEventW.restype = C.c_void_p
    event = C.c_void_p(kernel.CreateEventW(None, False, False, "Local\\PrismSpan.OpenGallery.v1"))
    if not event.value:
        raise C.WinError()
    if C.get_last_error() == 183:
        kernel.SetEvent(event)
        kernel.CloseHandle(event)
        return

    import webview
    from .tray import create_tray

    root = Path(os.environ["LOCALAPPDATA"]) / "PrismSpan"
    root.mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, handlers=[RotatingFileHandler(
        root / "app.log", maxBytes=512000, backupCount=1, encoding="utf-8")],
        format="%(asctime)s %(levelname)s %(message)s")

    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        seed_dir = next((p for p in (exe_dir / "wallpapers_hd" / "raw", exe_dir.parent / "wallpapers_hd" / "raw", exe_dir.parent.parent / "wallpapers_hd" / "raw") if p.is_dir()), None)
    else:
        seed_dir = Path(__file__).resolve().parents[2] / "wallpapers_hd" / "raw"

    app = App(root, seed_dir)
    server, url = start_server(app)
    stop = threading.Event()
    quitting = threading.Event()
    ready = threading.Event()

    webview.settings["ALLOW_FILE_URLS"] = False
    start_hidden = "--tray" in sys.argv
    window = webview.create_window(
        "PrismSpan",
        url,
        width=1240,
        height=860,
        min_size=(720, 520),
        background_color="#0B0D12",
        text_select=False,
        hidden=start_hidden,
    )

    def show_window():
        ready.wait(10)
        try:
            window.show()
            window.restore()
        except Exception:
            logging.exception("Failed to show gallery window")

    def on_closing():
        if not quitting.is_set():
            window.hide()
            return False

    window.events.closing += on_closing

    def scheduler():
        while not stop.is_set():
            try:
                rotation_check(app)
            except Exception:
                logging.exception("Daily rotation skipped")
            if stop.wait(3600):
                break

    def reopen():
        while kernel.WaitForSingleObject(event, 0xffffffff) == 0 and not stop.is_set():
            show_window()

    def quit_app(icon, _):
        quitting.set()
        stop.set()
        try:
            window.destroy()
        except Exception:
            pass
        icon.stop()

    def undo():
        app.processor.undo()
        return "已恢复上次壁纸"

    icon = create_tray(show_window, app.rotate, undo, quit_app)

    wake = threading.Thread(target=reopen, daemon=True)
    auto = threading.Thread(target=scheduler, daemon=False)
    wake.start()
    auto.start()

    def on_started():
        window.events.loaded.wait(15)
        ready.set()
        icon.run_detached()
        logging.info("Window host: native pywebview / Edge WebView2 (in-process)")

    try:
        webview.start(on_started, gui="edgechromium")
    finally:
        quitting.set()
        stop.set()
        kernel.SetEvent(event)
        try:
            icon.stop()
        except Exception:
            pass
        wake.join(2)
        server.shutdown()
        server.server_close()
        auto.join(2)
        kernel.CloseHandle(event)


if __name__ == "__main__":
    mp.freeze_support()
    main()

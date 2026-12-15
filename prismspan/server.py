import json
import logging
import mimetypes
import random
import shutil
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

from PIL import Image, UnidentifiedImageError

from .processor import Processor
from .sources import DownloadCancelled, Library, MAX_BYTES, public, source_url_for
from .store import Store, WEIGHTS
from .topology import Desktop, apply_monitor_offsets, bounds, clamp, clean_offsets, effective_offsets, normalize_physical_layout


WEB = (Path(sys._MEIPASS) / "prismspan" / "web") if getattr(sys, "frozen", False) else Path(__file__).with_name("web")


def copy_text_to_clipboard(text):
    if sys.platform != "win32":
        raise RuntimeError("系统剪贴板不可用")
    import ctypes
    from ctypes import wintypes

    CF_UNICODETEXT = 13
    GMEM_MOVEABLE = 0x0002
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.EmptyClipboard.argtypes = []
    user32.EmptyClipboard.restype = wintypes.BOOL
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    user32.SetClipboardData.restype = wintypes.HANDLE
    user32.CloseClipboard.argtypes = []
    user32.CloseClipboard.restype = wintypes.BOOL
    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.restype = wintypes.BOOL
    kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalFree.restype = wintypes.HGLOBAL

    encoded = (str(text) + "\0").encode("utf-16-le")
    hmem = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(encoded))
    if not hmem:
        raise OSError("分配剪贴板内存失败")
    ptr = kernel32.GlobalLock(hmem)
    if not ptr:
        kernel32.GlobalFree(hmem)
        raise OSError("锁定剪贴板内存失败")
    try:
        ctypes.memmove(ptr, encoded, len(encoded))
    finally:
        kernel32.GlobalUnlock(hmem)
    import time
    opened = False
    for _ in range(4):
        if user32.OpenClipboard(None):
            opened = True
            break
        time.sleep(0.02)
    if not opened:
        kernel32.GlobalFree(hmem)
        raise OSError("打开剪贴板失败")
    try:
        user32.EmptyClipboard()
        if not user32.SetClipboardData(CF_UNICODETEXT, hmem):
            kernel32.GlobalFree(hmem)
            raise OSError("写入剪贴板失败")
    finally:
        user32.CloseClipboard()


def windows_startup(enabled):
    import winreg
    if getattr(sys, "frozen", False):
        cmd = f'"{sys.executable}" --tray'
    else:
        launcher = WEB.parents[1] / "launch_prismspan.vbs"
        cmd = f'wscript.exe "{launcher}" --tray'
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as key:
        if enabled:
            winreg.SetValueEx(key, "PrismSpan", 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(key, "PrismSpan")
            except FileNotFoundError:
                pass


class App:
    def __init__(self, root, seed_dir=None, desktop=Desktop):
        self.store, self.desktop = Store(root), desktop
        self.library = Library(self.store, seed_dir)
        self.processor = Processor(self.store, desktop)

    def topology(self):
        with self.desktop() as desktop:
            native_monitors = desktop.monitors()
        settings = self.store.read()["settings"]
        ppi_align = settings.get("ppi_align", True)
        base_monitors, ppi_map = normalize_physical_layout(native_monitors) if ppi_align else (list(native_monitors), {})
        ppi_scaled = base_monitors != list(native_monitors)
        offsets = effective_offsets(settings, ppi_scaled)
        monitors = apply_monitor_offsets(base_monitors, offsets)
        l, t, r, b = bounds(monitors)
        return {"monitors": [vars(m) for m in monitors], "raw_monitors": [vars(m) for m in base_monitors],
                "native_monitors": [vars(m) for m in native_monitors], "ppi": ppi_map, "ppi_align": ppi_align,
                "ppi_scaled": ppi_scaled,
                "offsets": offsets, "left": l, "top": t, "width": r-l, "height": b-t}

    def daily(self, refresh=False):
        top = self.topology()
        return self.library.daily((top["width"], top["height"]), refresh)

    def more(self):
        top = self.topology()
        return self.library.more((top["width"], top["height"]))

    def search(self, keyword="", category="", page=1):
        top = self.topology()
        return self.library.search(keyword, (top["width"], top["height"]), category, page)

    def settings(self):
        from urllib.request import getproxies
        s = self.store.read()
        proxies = getproxies()
        sys_proxy = proxies.get("https") or proxies.get("http") or proxies.get("all") or ""
        return {**s["settings"], "orientation": s["settings"].get("orientation", "auto"),
                "ppi_align": s["settings"].get("ppi_align", True),
                "proxy": s["settings"].get("proxy", ""), "system_proxy": sys_proxy,
                "weights": s["weights"], "canUndo": bool(s["history"])}

    def update_settings(self, body):
        with self.store.edit() as s:
            old_ppi = s["settings"].get("ppi_align", True)
            for k in ("rotate", "startup", "ppi_align"):
                if k in body:
                    if type(body[k]) is not bool:
                        raise ValueError("Invalid switch")
                    s["settings"][k] = body[k]
            if "ppi_align" in body and body["ppi_align"] != old_ppi:
                s["settings"]["offsets"] = {}
                s["settings"]["offsets_space"] = "ppi" if body["ppi_align"] else "raw"
            if "source" in body:
                if body["source"] not in ("daily", "favorites", "applied"):
                    raise ValueError("Invalid rotation source")
                s["settings"]["source"] = body["source"]
            if "weights" in body:
                if not isinstance(body["weights"], dict) or not any(clamp(v, 0, 1) for v in body["weights"].values()):
                    raise ValueError("请至少保留一个偏好类别")
                values = {k: clamp(body["weights"].get(k, s["weights"].get(k, v)), 0, 1) for k, v in WEIGHTS.items()}
                s["weights"] = values
            if "proxy" in body:
                if not isinstance(body["proxy"], str):
                    raise ValueError("Invalid proxy value")
                proxy = body["proxy"].strip()
                if proxy and not proxy.startswith(("http://", "https://")):
                    raise ValueError("代理地址需以 http:// 或 https:// 开头")
                s["settings"]["proxy"] = proxy
            if "orientation" in body:
                if body["orientation"] not in ("auto", "landscape", "portrait", "all"):
                    raise ValueError("Invalid orientation filter")
                s["settings"]["orientation"] = body["orientation"]
            if "startup" in body:
                windows_startup(body["startup"])
        return self.settings()

    def rotate(self, source="daily"):
        pool = self.library.listing(source) if source in ("favorites", "applied") else self.daily()["items"]
        options = [i for i in pool if i["available"]]
        if not options:
            raise ValueError("图库中没有可用壁纸")
        last = self.store.read()["settings"].get("last_item")
        item = random.choice([i for i in options if i["id"] != last] or options)
        self.apply(item["id"], item["crop"] or {})
        return item["title"]

    def apply(self, key, crop, expected=None):
        try:
            path = self.library.materialize(key, priority=True)
            return self.processor.apply_wallpaper(
                str(path), crop, expected, key,
                progress_cb=lambda stage: self.library.set_progress(key, stage),
            )
        finally:
            self.library.set_progress(key, "idle")

    def command(self, action, body):
        if action == "refresh":
            return self.daily(True)
        if action == "more":
            return self.more()
        if action == "search":
            return self.search(body.get("q", ""), body.get("category", ""), body.get("page", 1))
        if action == "settings":
            return self.update_settings(body)
        if action == "favorite":
            if type(body["enabled"]) is not bool:
                raise ValueError("Invalid favorite state")
            self.store.favorite(body["id"], body["enabled"], body.get("crop", {}))
        elif action == "crop":
            self.store.save_crop(body["id"], body["crop"])
        elif action == "dismiss":
            self.store.dismiss(body["id"])
        elif action == "remove_applied":
            self.store.remove_applied(body["id"])
        elif action == "apply":
            return self.apply(body["id"], body.get("crop", {}), body.get("monitors"))
        elif action == "prefetch":
            return {"ok": True, "started": self.library.prefetch(body["id"])}
        elif action == "undo":
            self.processor.undo()
        elif action == "calibration":
            cleaned = clean_offsets(body.get("offsets", {}))
            with self.desktop() as desktop:
                native_monitors = desktop.monitors()
            with self.store.edit() as s:
                ppi_align = s["settings"].get("ppi_align", True)
                base_monitors = normalize_physical_layout(native_monitors)[0] if ppi_align else list(native_monitors)
                ppi_scaled = base_monitors != list(native_monitors)
                s["settings"]["offsets"] = cleaned
                s["settings"]["offsets_space"] = "ppi" if ppi_scaled else "raw"
            return self.topology()
        elif action == "calibration_pattern":
            return self.processor.apply_calibration_pattern()
        elif action == "copy_link":
            item = self.store.read()["items"].get(body.get("id"))
            if not item:
                raise KeyError(body.get("id"))
            url = source_url_for(item)
            if not url:
                raise ValueError("本地图片暂无在线原图链接")
            copy_text_to_clipboard(url)
            return {"ok": True, "url": url}
        elif action == "cleanup":
            self.library.clear_cache()
            self.processor.clear_unused_slices()
        else:
            raise KeyError(action)
        return {"ok": True}


class Handler(BaseHTTPRequestHandler):
    server_version = "PrismSpan/1"

    def log_message(self, *_):
        pass

    def headers_for(self, code, mime, size):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(size))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cache-Control", "private, max-age=86400" if mime.startswith("image/") else "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://th.wallhaven.cc https://w.wallhaven.cc https://upload.wikimedia.org https://thumb.wikimedia.org https://images-assets.nasa.gov; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        self.end_headers()

    def reply(self, result, code=200):
        data = json.dumps(result, ensure_ascii=False).encode()
        self.headers_for(code, "application/json; charset=utf-8", len(data))
        self.wfile.write(data)

    def file(self, path):
        with path.open("rb") as f:
            import os
            size = os.fstat(f.fileno()).st_size
            mime = {".js": "text/javascript", ".css": "text/css"}.get(path.suffix) or mimetypes.guess_type(path.name)[0]
            self.headers_for(200, mime or "application/octet-stream", size)
            shutil.copyfileobj(f, self.wfile)

    def handle_request(self, post):
        app = self.server.app
        host = f"127.0.0.1:{self.server.server_port}"
        if (self.headers.get("Host") != host or self.headers.get("Sec-Fetch-Site") == "cross-site"
                or self.headers.get("Origin", "http://" + host) != "http://" + host
                or post and self.headers.get("X-PrismSpan") != "1"):
            if post:
                try:
                    pending = int(self.headers.get("Content-Length", "0"))
                    if 0 < pending <= 16384:
                        self.rfile.read(pending)
                except (ValueError, OSError):
                    pass
            return self.reply({"error": "仅允许本机画廊访问"}, 403)
        url = urlsplit(self.path)
        path = url.path
        try:
            if post:
                upload = path == "/api/import"
                length = int(self.headers.get("Content-Length", "0"))
                if length < 0 or length > (MAX_BYTES if upload else 16384):
                    return self.reply({"error": "文件或请求过大"}, 413)
                if not path.startswith("/api/"):
                    raise KeyError(path)
                raw = self.rfile.read(length)
                if upload:
                    name = parse_qs(url.query).get("name", ["本地壁纸"])[0]
                    item = app.library.ingest(raw, Path(name).stem)
                    return self.reply(public(item, app.store.read()))
                body = json.loads(raw or b"{}")
                if not isinstance(body, dict):
                    raise ValueError("Invalid JSON object")
                return self.reply(app.command(path[5:], body))
            if path in ("/", "/index.html", "/styles.css", "/app.js", "/prism.svg"):
                return self.file(WEB / (path[1:] or "index.html"))
            if path.startswith("/icons/") and path.count("/") == 2 and path.endswith(".svg"):
                return self.file(WEB / "icons" / Path(path).name)
            if path in ("/api/topology", "/api/daily", "/api/settings"):
                return self.reply(getattr(app, path[5:])())
            if path in ("/api/favorites", "/api/applied", "/api/local"):
                return self.reply({"items": app.library.listing(path[5:])})
            if path.startswith("/api/progress/"):
                key = path.split("/", 3)[3]
                return self.reply(app.library.get_progress(key))
            if path.startswith(("/api/thumbnail/", "/api/image/", "/api/original/")):
                _, _, kind, key = path.split("/")
                if kind == "original":
                    return self.file(app.library.materialize(key))
                return self.file(app.library.preview(key, kind == "thumbnail"))
            raise KeyError(path)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except DownloadCancelled:
            self.headers_for(204, "text/plain; charset=utf-8", 0)
        except (KeyError, FileNotFoundError):
            self.reply({"error": "作品或文件不存在，可能已被移动"}, 404)
        except (ValueError, TypeError, UnidentifiedImageError, Image.DecompressionBombError) as exc:
            self.reply({"error": str(exc) if not isinstance(exc, UnidentifiedImageError) else "无法识别此图片"}, 400)
        except (HTTPError, URLError, TimeoutError) as exc:
            logging.warning("Remote fetch failed for %s: %s", path, exc)
            self.reply({"error": "原图下载超时或网络受限，请在设置中检查代理后重试"}, 502)
        except OSError as exc:
            logging.exception("System/IO request failed: %s", path)
            detail = f" ({exc})" if str(exc) else ""
            self.reply({"error": f"系统上屏或文件读写失败{detail}，请检查桌面背景设置或显示器连接"}, 500)
        except Exception:
            logging.exception("Gallery request failed: %s", path)
            self.reply({"error": "操作未完成，请检查显示器连接、原图或应用日志"}, 500)

    def do_GET(self):
        self.handle_request(False)

    def do_POST(self):
        self.handle_request(True)


class GalleryHTTPServer(ThreadingHTTPServer):
    # Wait for in-flight apply/undo transactions on shutdown.
    daemon_threads = False

    def get_request(self):
        sock, address = super().get_request()
        sock.settimeout(180)
        return sock, address


def start_server(app):
    server = GalleryHTTPServer(("127.0.0.1", 0), Handler)
    server.app = app
    threading.Thread(target=server.serve_forever, daemon=True, name="gallery-http").start()
    return server, f"http://127.0.0.1:{server.server_port}"

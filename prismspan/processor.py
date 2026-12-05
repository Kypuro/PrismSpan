"""Prepare every slice before touching Windows; keep the previous desktop recoverable."""
import logging
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from uuid import uuid4

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from .topology import (
    Desktop,
    apply_monitor_offsets,
    bounds,
    compute_viewport_crops,
    effective_offsets,
    normalize_physical_layout,
    set_system_wallpaper_fallback,
)


def ensure_lossless_wallpaper_quality():
    try:
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop") as key:
            winreg.SetValueEx(key, "JPEGImportQuality", 0, winreg.REG_DWORD, 100)
    except Exception:
        pass


def snapshot(desktop, monitors):
    try:
        pos = desktop.position()
    except OSError:
        pos = 4
    paths = {}
    for m in monitors:
        try:
            paths[m.id] = desktop.wallpaper(m.id)
        except OSError:
            paths[m.id] = ""
    return {"position": pos, "paths": paths}


def restore(desktop, snap):
    errors = []
    for key, path in snap["paths"].items():
        if not path:
            continue
        try:
            desktop.set_wallpaper(key, path)
        except OSError as exc:
            errors.append(str(exc))
    try:
        desktop.set_position(snap["position"])
    except OSError as exc:
        errors.append(str(exc))
    if errors:
        raise OSError("; ".join(errors))


class Processor:
    def __init__(self, store, desktop=Desktop):
        self.store, self.desktop = store, desktop
        self.lock = Lock()
        self.slices = store.root / "slices"

    def _apply_slices(self, desktop, raw_monitors, monitors, folder, item_id=None, record_history=True, crop=None):
        before = snapshot(desktop, raw_monitors)
        already_cal = any(p and (Path(p).parent / ".calibration").is_file() for p in before["paths"].values())
        push_hist = record_history and not already_cal
        old_history = self.store.read()["history"]
        if push_hist:
            self.store.push_history(before)
        try:
            is_real = isinstance(desktop, Desktop)
            if is_real:
                ensure_lossless_wallpaper_quality()
                try:
                    desktop.enable(True)
                except OSError:
                    pass
            # Pick the Windows primary monitor (0, 0) or largest-area monitor as primary_slice.
            primary_idx = next(
                (i for i, rm in enumerate(raw_monitors) if rm.left == 0 and rm.top == 0),
                max(range(len(monitors)), key=lambda i: monitors[i].size[0] * monitors[i].size[1]),
            )
            slice_paths = [str((folder / f"{n}.png").resolve()) for n in range(len(monitors))]
            primary_slice = slice_paths[primary_idx]
            pos_set = False
            try:
                desktop.set_position(4)  # DWPOS_FILL
                pos_set = True
            except OSError:
                if not is_real:
                    raise
            # IMPORTANT: Never call set_wallpaper(None, ...) in multi-monitor mode — on Windows 10/11
            # Explorer's async global wallpaper task can overwrite subsequent per-monitor slices.
            if is_real and len(monitors) == 1:
                try:
                    desktop.set_wallpaper(None, primary_slice)
                except OSError:
                    pass
            applied_any = False
            last_err = None
            for n, m in enumerate(monitors):
                try:
                    desktop.set_wallpaper(m.id, slice_paths[n])
                    applied_any = True
                except OSError as exc:
                    if not is_real:
                        raise
                    logging.warning("set_wallpaper failed for %s: %s", m.id, exc)
                    last_err = exc
            if is_real and len(monitors) > 1 and applied_any:
                # Verify each active monitor kept its own slice; retry once if Explorer raced.
                mismatched = []
                for n, m in enumerate(monitors):
                    try:
                        cur = desktop.wallpaper(m.id)
                        if cur and Path(cur).resolve() != Path(slice_paths[n]).resolve():
                            mismatched.append((m.id, slice_paths[n]))
                    except OSError:
                        pass
                if mismatched:
                    time.sleep(0.15)
                    for mid, sp in mismatched:
                        try:
                            desktop.set_wallpaper(mid, sp)
                        except OSError as exc:
                            logging.warning("Retry set_wallpaper failed for %s: %s", mid, exc)
                # Also refresh disconnected/virtual displays (e.g. UU Remote) individually.
                active_ids = {m.id for m in monitors}
                try:
                    for mid in desktop.all_monitor_ids():
                        if mid and mid not in active_ids:
                            try:
                                desktop.set_wallpaper(mid, primary_slice)
                            except OSError:
                                pass
                except OSError:
                    pass
            if is_real and (not applied_any or (last_err and len(monitors) == 1)):
                set_system_wallpaper_fallback(primary_slice)
            if not pos_set:
                try:
                    desktop.set_position(4)
                except OSError:
                    pass
            if item_id is not None:
                with self.store.edit() as s:
                    s["settings"]["last_item"] = item_id
                self.store.record_applied(item_id, crop)
        except Exception:
            restore(desktop, before)
            if push_hist:
                with self.store.edit() as s:
                    s["history"] = old_history
            raise

    def apply_wallpaper(self, path, crop=None, expected=None, item_id=None, progress_cb=None):
        with self.lock, self.desktop() as desktop:
            raw_monitors = desktop.monitors()
            settings = self.store.read()["settings"]
            ppi_align = settings.get("ppi_align", True)
            base_monitors = normalize_physical_layout(raw_monitors)[0] if ppi_align else list(raw_monitors)
            ppi_scaled = base_monitors != list(raw_monitors)
            offsets = effective_offsets(settings, ppi_scaled)
            monitors = apply_monitor_offsets(base_monitors, offsets)
            if expected is not None and expected not in (
                [vars(m) for m in monitors],
                [vars(m) for m in base_monitors],
                [vars(m) for m in raw_monitors],
            ):
                raise ValueError("显示器布局已改变，请刷新工作台后再上屏")
            native_sizes = {rm.id: rm.size for rm in raw_monitors}
            folder = self.slices / uuid4().hex
            folder.mkdir(parents=True)
            keep = False
            try:
                if progress_cb:
                    progress_cb("slicing")
                with Image.open(path) as raw:
                    orient = raw.getexif().get(274, 1)
                    img = ImageOps.exif_transpose(raw) if orient not in (None, 1) else raw
                    if img.mode != "RGB":
                        img = img.convert("RGB")
                    else:
                        img.load()
                    plan = compute_viewport_crops(*img.size, monitors, **(crop or {}), native_sizes=native_sizes)
                    sharpen = plan["native_ratio"] >= 0.85

                    def render_tile(n, m):
                        tile = img.resize(native_sizes[m.id], Image.Resampling.LANCZOS, box=plan["crops"][m.id])
                        if sharpen:
                            tile = tile.filter(ImageFilter.UnsharpMask(radius=0.8, percent=40, threshold=2))
                        tile.save(folder / f"{n}.png", compress_level=1)

                    if len(monitors) > 1:
                        with ThreadPoolExecutor(max_workers=min(4, len(monitors))) as pool:
                            futs = [pool.submit(render_tile, n, m) for n, m in enumerate(monitors)]
                            for f in futs:
                                f.result()
                    else:
                        render_tile(0, monitors[0])
                if progress_cb:
                    progress_cb("applying")
                self._apply_slices(desktop, raw_monitors, monitors, folder, item_id=item_id, record_history=True, crop=crop)
                keep = True
                if progress_cb:
                    progress_cb("done")
                return {"sharpness": plan["sharpness"], "native_ratio": plan["native_ratio"]}
            finally:
                if not keep:
                    shutil.rmtree(folder)

    def apply_calibration_pattern(self):
        """Render a crisp cross-screen horizontal + 45-degree diagonal ruler directly to all monitors."""
        with self.lock, self.desktop() as desktop:
            raw_monitors = desktop.monitors()
            settings = self.store.read()["settings"]
            ppi_align = settings.get("ppi_align", True)
            base_monitors = normalize_physical_layout(raw_monitors)[0] if ppi_align else list(raw_monitors)
            ppi_scaled = base_monitors != list(raw_monitors)
            offsets = effective_offsets(settings, ppi_scaled)
            monitors = apply_monitor_offsets(base_monitors, offsets)
            native_sizes = {rm.id: rm.size for rm in raw_monitors}
            l, t, r, b = bounds(monitors)
            cw, ch = max(1, r - l), max(1, b - t)
            cy = ch // 2

            folder = self.slices / uuid4().hex
            folder.mkdir(parents=True)
            keep = False
            try:
                (folder / ".calibration").write_text("1", encoding="utf-8")

                def render_cal_tile(n, m):
                    nw, nh = native_sizes[m.id]
                    sx = nw / max(1, m.size[0])
                    sy = nh / max(1, m.size[1])
                    ox = m.left - l
                    oy = m.top - t
                    tile = Image.new("RGB", (nw, nh), (14, 18, 25))
                    draw = ImageDraw.Draw(tile)
                    # Fine grid every 80 canvas units
                    gx = ((ox // 80) * 80)
                    while gx <= ox + m.size[0] + 80:
                        px = int(round((gx - ox) * sx))
                        if 0 <= px < nw:
                            draw.line([(px, 0), (px, nh)], fill=(28, 38, 50), width=1)
                        gx += 80
                    gy = ((oy // 80) * 80)
                    while gy <= oy + m.size[1] + 80:
                        py = int(round((gy - oy) * sy))
                        if 0 <= py < nh:
                            draw.line([(0, py), (nw, py)], fill=(28, 38, 50), width=1)
                        gy += 80
                    # Bright cyan/mint horizontal alignment lines every 160 canvas units
                    hy = ((oy // 160) * 160)
                    while hy <= oy + m.size[1] + 160:
                        py = int(round((hy - oy) * sy))
                        if 0 <= py < nh:
                            draw.line([(0, py), (nw, py)], fill=(86, 224, 196), width=max(2, int(round(2.5 * sy))))
                        hy += 160
                    # 45-degree diagonals across the global canvas to reveal BOTH vertical offset & bezel gap
                    step = 280
                    for k in range(-ch - step, cw + ch + step, step):
                        # y = x - k  =>  canvas (k, 0) to (k + ch, ch)
                        x0, y0 = (k - ox) * sx, (0 - oy) * sy
                        x1, y1 = (k + ch - ox) * sx, (ch - oy) * sy
                        draw.line([(x0, y0), (x1, y1)], fill=(96, 178, 255), width=max(2, int(round(2 * sy))))
                        # y = -x + k  =>  canvas (k, 0) to (k - ch, ch)
                        x2, y2 = (k - ox) * sx, (0 - oy) * sy
                        x3, y3 = (k - ch - ox) * sx, (ch - oy) * sy
                        draw.line([(x2, y2), (x3, y3)], fill=(196, 148, 255), width=max(2, int(round(2 * sy))))
                    # Bold coral-gold master horizon line at global canvas vertical center
                    py_mid = int(round((cy - oy) * sy))
                    if -10 <= py_mid <= nh + 10:
                        draw.line([(0, py_mid), (nw, py_mid)], fill=(255, 184, 77), width=max(4, int(round(5 * sy))))
                    # Subtle border frame on each display edge
                    draw.rectangle([0, 0, nw - 1, nh - 1], outline=(110, 232, 200), width=3)
                    tile.save(folder / f"{n}.png", compress_level=1)

                if len(monitors) > 1:
                    with ThreadPoolExecutor(max_workers=min(4, len(monitors))) as pool:
                        futs = [pool.submit(render_cal_tile, n, m) for n, m in enumerate(monitors)]
                        for f in futs:
                            f.result()
                else:
                    render_cal_tile(0, monitors[0])
                self._apply_slices(desktop, raw_monitors, monitors, folder, item_id=None, record_history=True)
                keep = True
                return {"ok": True}
            finally:
                if not keep:
                    shutil.rmtree(folder)

    def undo(self):
        with self.lock, self.desktop() as desktop:
            history = self.store.read()["history"]
            if not history:
                raise ValueError("没有可撤销的壁纸")
            target = history[-1]
            monitors = desktop.monitors()
            if set(target["paths"]) != {m.id for m in monitors}:
                raise ValueError("显示器布局已改变；恢复原连接后可以撤销")
            if any(p and not Path(p).is_file() for p in target["paths"].values()):
                raise ValueError("原壁纸文件已移动，未更改桌面")
            before = snapshot(desktop, monitors)
            try:
                restore(desktop, target)
                with self.store.edit() as s:
                    s["history"].pop()
            except Exception:
                restore(desktop, before)
                raise

    def clear_unused_slices(self):
        with self.lock, self.desktop() as desktop:
            history = self.store.read()["history"] + [snapshot(desktop, desktop.monitors())]
            keep = {Path(p).resolve().parent for h in history for p in h["paths"].values() if p}
            for folder in self.slices.glob("*"):
                if (folder.is_dir() and not folder.is_symlink() and not folder.is_junction()
                        and len(folder.name) == 32 and all(c in "0123456789abcdef" for c in folder.name)
                        and folder.resolve().parent == self.slices.resolve() and folder.resolve() not in keep):
                    shutil.rmtree(folder)
